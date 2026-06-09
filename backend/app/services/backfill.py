"""历史数据回补后台执行服务"""
import threading
import uuid
import time
import json
import logging
import logging.handlers
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, Optional

from sqlalchemy import create_engine

from app.config import settings
from app.database import SessionLocal
from app.models.system import BackfillTask
from app.models import StockSpot, StockBasic

logger = logging.getLogger(__name__)

# 配置文件日志（独立于 stdout，方便事后排查）
_LOG_DIR = Path(__file__).parent.parent.parent / "data" / "logs"
_LOG_DIR.mkdir(parents=True, exist_ok=True)
_file_handler = logging.handlers.RotatingFileHandler(
    _LOG_DIR / "backfill.log",
    maxBytes=10 * 1024 * 1024,  # 10MB
    backupCount=5,
    encoding="utf-8",
)
_file_handler.setFormatter(logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
))
logger.addHandler(_file_handler)


class BackfillService:
    """历史数据回补服务"""

    # 任务状态字典（内存中）
    _tasks: Dict[str, dict] = {}
    _threads: Dict[str, threading.Thread] = {}

    # 数据目录
    DATA_DIR = Path(__file__).parent.parent.parent / "data"

    def __init__(self):
        # 确保数据目录存在
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)

        # 使用主应用的数据库连接（带 pool_pre_ping 防断连）
        self.Session = SessionLocal

    def create_task(self, start_date: date, end_date: date) -> str:
        """
        创建回补任务

        :param start_date: 开始日期
        :param end_date: 结束日期
        :return: 任务ID
        """
        task_id = str(uuid.uuid4())

        # 创建任务记录
        task_data = {
            "task_id": task_id,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "status": "pending",
            "progress": 0,
            "total_days": 0,
            "completed_days": 0,
            "total_records": 0,
            "created_at": datetime.now().isoformat(),
        }

        # 保存到内存和数据库
        self._tasks[task_id] = task_data
        self._save_task_to_db(task_data)

        # 启动后台线程
        thread = threading.Thread(
            target=self._execute_backfill,
            args=(task_id, start_date, end_date),
            daemon=False  # 非守护线程，确保任务完成
        )
        thread.start()
        self._threads[task_id] = thread

        logger.info(f"创建回补任务: {task_id}, 范围: {start_date} ~ {end_date}")

        return task_id

    def get_task(self, task_id: str) -> Optional[dict]:
        """
        获取任务信息

        :param task_id: 任务ID
        :return: 任务信息字典
        """
        # 优先从内存获取
        if task_id in self._tasks:
            return self._tasks[task_id]

        # 从数据库获取
        session = self.Session()
        try:
            task = session.query(BackfillTask).filter_by(task_id=task_id).first()
            if task:
                return {
                    "task_id": task.task_id,
                    "start_date": task.start_date.isoformat(),
                    "end_date": task.end_date.isoformat(),
                    "status": task.status,
                    "progress": task.progress,
                    "total_days": task.total_days,
                    "completed_days": task.completed_days,
                    "total_records": task.total_records,
                    "error_message": task.error_message,
                    "created_at": task.created_at.isoformat() if task.created_at else None,
                    "started_at": task.started_at.isoformat() if task.started_at else None,
                    "completed_at": task.completed_at.isoformat() if task.completed_at else None,
                }
        finally:
            session.close()

        return None

    def get_all_tasks(self) -> list:
        """获取所有任务列表"""
        session = self.Session()
        try:
            tasks = session.query(BackfillTask).order_by(BackfillTask.created_at.desc()).all()
            return [
                {
                    "task_id": t.task_id,
                    "start_date": t.start_date.isoformat(),
                    "end_date": t.end_date.isoformat(),
                    "status": t.status,
                    "progress": t.progress,
                    "total_days": t.total_days,
                    "completed_days": t.completed_days,
                    "total_records": t.total_records,
                    "error_message": t.error_message,
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                    "started_at": t.started_at.isoformat() if t.started_at else None,
                    "completed_at": t.completed_at.isoformat() if t.completed_at else None,
                }
                for t in tasks
            ]
        finally:
            session.close()

    def cancel_task(self, task_id: str) -> bool:
        """
        取消任务

        :param task_id: 任务ID
        :return: 是否成功
        """
        if task_id not in self._tasks:
            logger.warning(f"任务不存在: {task_id}")
            return False

        task = self._tasks[task_id]

        if task["status"] not in ["pending", "running"]:
            logger.warning(f"任务状态不允许取消: {task['status']}")
            return False

        # 更新状态
        task["status"] = "cancelled"
        task["completed_at"] = datetime.now().isoformat()
        self._update_task_in_db(task_id, {"status": "cancelled", "completed_at": datetime.now()})

        logger.info(f"取消任务: {task_id}")

        return True

    def delete_task(self, task_id: str) -> bool:
        """
        删除任务记录

        :param task_id: 任务ID
        :return: 是否成功
        """
        session = self.Session()
        try:
            task = session.query(BackfillTask).filter_by(task_id=task_id).first()
            if not task:
                return False

            session.delete(task)
            session.commit()

            # 从内存中删除
            if task_id in self._tasks:
                del self._tasks[task_id]

            logger.info(f"删除任务记录: {task_id}")
            return True
        except Exception as e:
            logger.error(f"删除任务失败: {e}")
            session.rollback()
            return False
        finally:
            session.close()

    def delete_all_tasks(self) -> int:
        """
        删除所有任务记录

        :return: 删除的数量
        """
        session = self.Session()
        try:
            count = session.query(BackfillTask).delete()
            session.commit()

            # 清空内存缓存
            self._tasks.clear()

            logger.info(f"删除所有任务记录: {count} 条")
            return count
        except Exception as e:
            logger.error(f"删除所有任务失败: {e}")
            session.rollback()
            return 0
        finally:
            session.close()

    def _execute_backfill(self, task_id: str, start_date: date, end_date: date):
        """
        执行回补任务（后台线程）

        :param task_id: 任务ID
        :param start_date: 开始日期
        :param end_date: 结束日期
        """
        task = self._tasks[task_id]

        try:
            # 更新状态为运行中
            task["status"] = "running"
            task["started_at"] = datetime.now().isoformat()
            self._update_task_in_db(task_id, {
                "status": "running",
                "started_at": datetime.now()
            })

            # 初始化 Tushare 服务
            from app.services.tushare import TushareService
            tushare = TushareService()

            # 获取交易日历
            logger.info(f"获取交易日历: {start_date} ~ {end_date}")
            trade_dates = tushare.get_trade_calendar(start_date, end_date)

            # 如果交易日历为空（可能是API限流），则遍历日期范围内的每一天
            if not trade_dates:
                logger.warning("交易日历为空，将尝试遍历日期范围内的每一天")
                current = start_date
                while current <= end_date:
                    # 排除周末（周六、周日）
                    if current.weekday() < 5:  # 0-4 表示周一到周五
                        trade_dates.append(current.isoformat())
                    current += timedelta(days=1)

                if not trade_dates:
                    raise ValueError("日期范围内没有交易日")

            task["total_days"] = len(trade_dates)
            self._update_task_in_db(task_id, {"total_days": len(trade_dates)})

            logger.info(f"获取到 {len(trade_dates)} 个交易日")

            # 按日期循环获取数据
            session = self.Session()

            # 获取当前股票总数作为动态阈值
            total_stock_count = session.query(StockBasic).count()
            # 当基础信息表为空时，使用默认阈值5000（A股约5000+只）
            if total_stock_count > 0:
                min_expected_count = int(total_stock_count * 0.95)  # 95%阈值
            else:
                min_expected_count = 5000
                logger.warning("cn_stock_basic 表为空，使用默认阈值 5000")
            logger.info(f"当前股票总数: {total_stock_count}, 最小期望数据量: {min_expected_count}")

            for i, trade_date in enumerate(trade_dates):
                # 检查是否被取消或暂停
                if task["status"] in ["cancelled", "paused"]:
                    logger.info(f"任务已取消/暂停，停止执行: {task_id}")
                    break

                try:
                    # 检查是否已有数据
                    existing_count = session.query(StockSpot).filter(
                        StockSpot.date == date.fromisoformat(trade_date)
                    ).count()

                    # 数据量正常则跳过
                    if existing_count >= min_expected_count:
                        logger.info(f"[SKIP] {trade_date}: 已有 {existing_count} 条数据，阈值 {min_expected_count}，跳过")
                        task["completed_days"] = i + 1
                        task["progress"] = int((i + 1) / task["total_days"] * 100)
                        # 每5天或最后一天同步进度到数据库
                        if (i + 1) % 5 == 0 or (i + 1) == len(trade_dates):
                            self._update_task_in_db(task_id, {
                                "completed_days": i + 1,
                                "progress": task["progress"],
                                "total_records": task["total_records"],
                            })
                        continue

                    # 数据量异常则重新获取
                    if existing_count > 0 and existing_count < min_expected_count:
                        logger.warning(f"[INCOMPLETE] {trade_date}: 数据量异常 ({existing_count} < {min_expected_count})，重新获取")
                    elif existing_count == 0:
                        logger.info(f"[FETCH] {trade_date}: 无数据，开始获取")

                    # 获取日线数据
                    # 转换日期格式: '2025-01-02' -> '20250102'
                    trade_date_api_format = trade_date.replace('-', '')
                    df = tushare.get_daily_quote(trade_date_api_format)

                    if df is None or df.empty:
                        logger.error(f"[EMPTY_RESPONSE] {trade_date}: API返回为空 (交易日但无数据，可能是权限或频率限制)")
                        task["completed_days"] = i + 1
                        task["progress"] = int((i + 1) / task["total_days"] * 100)
                        continue

                    # 删除旧数据
                    session.query(StockSpot).filter(
                        StockSpot.date == date.fromisoformat(trade_date)
                    ).delete()

                    # 批量插入新数据
                    records = self._map_dataframe_to_records(df, date.fromisoformat(trade_date))
                    session.bulk_insert_mappings(StockSpot, records)
                    session.commit()

                    count = len(records)
                    task["completed_days"] = i + 1
                    task["total_records"] += count
                    task["progress"] = int((i + 1) / task["total_days"] * 100)

                    # 每5天更新一次数据库进度
                    if (i + 1) % 5 == 0:
                        self._update_task_in_db(task_id, {
                            "completed_days": i + 1,
                            "total_records": task["total_records"],
                            "progress": task["progress"]
                        })

                    logger.info(f"[{i+1}/{len(trade_dates)}] {trade_date}: 保存 {count} 条")

                    # 限流控制
                    time.sleep(0.5)

                except Exception as e:
                    logger.error(f"[ERROR] {trade_date}: 处理失败 - {e}", exc_info=True)
                    session.rollback()
                    # 继续下一个日期

            session.close()

            # 汇总日志
            logger.info(f"=== 回补任务 {task_id} 执行完毕 ===")
            logger.info(f"状态: {task['status']}, 总天数: {task['total_days']}, 完成: {task['completed_days']}, 总记录: {task['total_records']}")

            # 更新完成状态
            if task["status"] == "running":
                task["completed_at"] = datetime.now().isoformat()

                # 如果没有获取任何数据 且 没有完成所有天数，标记为失败
                if task["total_records"] == 0 and task["completed_days"] < task["total_days"]:
                    task["status"] = "failed"
                    task["error_message"] = "未获取任何数据，任务失败"
                    logger.error(f"任务失败: {task_id} - 未获取任何数据")

                    self._update_task_in_db(task_id, {
                        "status": "failed",
                        "completed_at": datetime.now(),
                        "progress": 100,
                        "total_records": 0,
                        "error_message": task["error_message"]
                    })
                else:
                    # 成功获取数据
                    task["status"] = "completed"
                    logger.info(f"任务成功完成: {task_id}, 共保存 {task['total_records']} 条记录")

                    self._update_task_in_db(task_id, {
                        "status": "completed",
                        "completed_at": datetime.now(),
                        "progress": 100,
                        "total_records": task["total_records"]
                    })

        except Exception as e:
            logger.error(f"任务执行失败: {task_id} - {e}")
            task["status"] = "failed"
            task["error_message"] = str(e)
            task["completed_at"] = datetime.now().isoformat()
            self._update_task_in_db(task_id, {
                "status": "failed",
                "error_message": str(e),
                "completed_at": datetime.now()
            })

    def _map_dataframe_to_records(self, df, trade_date: date) -> list:
        """将DataFrame映射为数据库记录"""
        records = []

        for _, row in df.iterrows():
            try:
                # 计算振幅
                amplitude = None
                if row.get('high') and row.get('low') and row.get('pre_close'):
                    pre_close = row['pre_close']
                    if pre_close and pre_close != 0:
                        amplitude = round((row['high'] - row['low']) / pre_close * 100, 2)

                record = {
                    "date": trade_date,
                    "code": row.get('ts_code', '').split('.')[0] if row.get('ts_code') else '',
                    "new_price": row.get('close'),
                    "change_rate": row.get('pct_chg'),
                    "ups_downs": row.get('change'),
                    "volume": int(row.get('vol', 0) * 100) if row.get('vol') else None,  # 手转股
                    "deal_amount": int(row.get('amount', 0) * 1000) if row.get('amount') else None,  # 千元转元
                    "amplitude": amplitude,
                    "turnoverrate": None,
                    "open_price": row.get('open'),
                    "high_price": row.get('high'),
                    "low_price": row.get('low'),
                    "pre_close_price": row.get('pre_close'),
                }
                records.append(record)
            except Exception as e:
                logger.warning(f"映射记录失败: {e}")
                continue

        return records

    def _save_task_to_db(self, task_data: dict):
        """保存任务到数据库"""
        session = self.Session()
        try:
            task = BackfillTask(
                task_id=task_data["task_id"],
                start_date=date.fromisoformat(task_data["start_date"]),
                end_date=date.fromisoformat(task_data["end_date"]),
                status=task_data["status"],
                progress=task_data["progress"],
                total_days=task_data.get("total_days"),
                completed_days=task_data.get("completed_days", 0),
                total_records=task_data.get("total_records", 0),
            )
            session.add(task)
            session.commit()
        finally:
            session.close()

    def _update_task_in_db(self, task_id: str, updates: dict):
        """更新任务状态到数据库"""
        session = self.Session()
        try:
            task = session.query(BackfillTask).filter_by(task_id=task_id).first()
            if task:
                for key, value in updates.items():
                    setattr(task, key, value)
                session.commit()
        finally:
            session.close()


# 全局服务实例
backfill_service = BackfillService()