"""基本面数据获取任务"""
import logging
from datetime import date, datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.daily_basic import StockDailyBasic
from app.services.tushare import TushareService
from app.services.indicator import IndicatorService
from jobs.tasks.base_task import BaseTask

logger = logging.getLogger(__name__)


class FetchDailyBasicTask(BaseTask):
    """基本面数据获取任务"""

    def __init__(self):
        super().__init__(name="fetch_daily_basic", job_type="basic")

    def run(self, db: Session) -> dict:
        """
        执行基本面数据获取任务

        :param db: 数据库会话
        :return: 任务执行结果
        """
        today = date.today()
        trade_date_str = today.strftime("%Y%m%d")

        logger.info(f"开始获取 {today} 的基本面数据")

        result = {
            "success_count": 0,
            "error_count": 0,
            "log_detail": ""
        }

        try:
            # 1. 获取基本面数据
            tushare_service = TushareService()
            df = tushare_service.get_daily_basic(trade_date_str)

            if df is None or df.empty:
                logger.warning(f"未获取到 {today} 的基本面数据")
                result["log_detail"] = f"未获取到 {trade_date_str} 的基本面数据"
                return result

            logger.info(f"获取到 {len(df)} 条基本面数据")

            # 2. 清理当日旧数据
            deleted_count = db.query(StockDailyBasic).filter(
                StockDailyBasic.trade_date == today
            ).delete()
            if deleted_count > 0:
                logger.info(f"删除了 {deleted_count} 条旧数据")

            # 3. 保存新数据
            success_count = 0
            error_count = 0

            for _, row in df.iterrows():
                try:
                    # 创建记录
                    basic_data = StockDailyBasic(
                        trade_date=today,
                        ts_code=row.get('ts_code'),
                        code=row.get('code'),
                        close=row.get('close'),
                        turnover_rate=row.get('turnover_rate'),
                        turnover_rate_f=row.get('turnover_rate_f'),
                        volume_ratio=row.get('volume_ratio'),
                        pe=row.get('pe'),
                        pe_ttm=row.get('pe_ttm'),
                        pb=row.get('pb'),
                        ps=row.get('ps'),
                        ps_ttm=row.get('ps_ttm'),
                        dv_ratio=row.get('dv_ratio'),
                        dv_ttm=row.get('dv_ttm'),
                        total_share=row.get('total_share'),
                        float_share=row.get('float_share'),
                        free_share=row.get('free_share'),
                        total_mv=row.get('total_mv'),
                        circ_mv=row.get('circ_mv')
                    )

                    db.add(basic_data)
                    success_count += 1

                except Exception as e:
                    logger.warning(f"保存股票 {row.get('ts_code', 'unknown')} 基本面数据失败: {e}")
                    error_count += 1
                    continue

            db.commit()
            logger.info(f"基本面数据保存完成: 成功 {success_count} 条，失败 {error_count} 条")

            # 4. 计算技术指标
            logger.info("开始计算技术指标")
            indicator_service = IndicatorService()
            indicator_count = indicator_service.calculate_indicators(db, today)
            logger.info(f"技术指标计算完成: 成功 {indicator_count} 条")

            result["success_count"] = success_count
            result["error_count"] = error_count
            result["log_detail"] = f"基本面数据: 成功{success_count}条, 失败{error_count}条; 技术指标: 成功{indicator_count}条"

        except Exception as e:
            logger.error(f"获取基本面数据失败: {e}", exc_info=True)
            result["error_count"] = 1
            result["log_detail"] = f"任务执行失败: {str(e)}"
            raise

        return result