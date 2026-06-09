"""实时行情数据获取任务"""
import logging
from datetime import date, datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.stock import StockSpot
from app.services.tushare import TushareService
from jobs.tasks.base_task import BaseTask

logger = logging.getLogger(__name__)


class FetchRealtimeTask(BaseTask):
    """实时行情数据获取任务"""

    def __init__(self):
        super().__init__(name="fetch_realtime", job_type="realtime")

    def run(self, db: Session) -> dict:
        """
        执行实时行情数据获取任务

        :param db: 数据库会话
        :return: 任务执行结果
        """
        today = date.today()
        trade_date_str = today.strftime("%Y%m%d")

        logger.info(f"开始获取 {today} 的实时行情数据")

        result = {
            "success_count": 0,
            "error_count": 0,
            "log_detail": ""
        }

        try:
            # 1. 获取实时行情数据
            tushare_service = TushareService()
            df = tushare_service.get_daily_quote(trade_date_str)

            if df is None or df.empty:
                logger.warning(f"未获取到 {today} 的实时行情数据")
                result["log_detail"] = f"未获取到 {trade_date_str} 的实时行情数据"
                return result

            logger.info(f"获取到 {len(df)} 条实时行情数据")

            # 2. 清理当日旧数据
            deleted_count = db.query(StockSpot).filter(
                StockSpot.date == today
            ).delete()
            if deleted_count > 0:
                logger.info(f"删除了 {deleted_count} 条旧数据")

            # 3. 保存新数据
            success_count = 0
            error_count = 0
            seen_codes = set()  # 用于去重

            for _, row in df.iterrows():
                try:
                    # 字段映射
                    ts_code = row.get('ts_code', '')
                    code = ts_code.split('.')[0] if ts_code else row.get('symbol', '')

                    # 跳过重复的股票代码
                    if code in seen_codes:
                        continue
                    seen_codes.add(code)

                    close = row.get('close')
                    pct_chg = row.get('pct_chg')
                    change = row.get('change')
                    vol = row.get('vol')
                    amount = row.get('amount')
                    open_price = row.get('open')
                    high = row.get('high')
                    low = row.get('low')
                    pre_close = row.get('pre_close')

                    # 计算涨跌额和涨跌幅（如果接口没有提供）
                    if change is None and close is not None and pre_close is not None and pre_close != 0:
                        change = round(close - pre_close, 3)
                    if pct_chg is None and change is not None and pre_close is not None and pre_close != 0:
                        pct_chg = round(change / pre_close * 100, 2)

                    # 计算振幅
                    amplitude = None
                    if high is not None and low is not None and pre_close and pre_close != 0:
                        amplitude = round((high - low) / pre_close * 100, 2)

                    # 创建记录
                    stock_spot = StockSpot(
                        date=today,
                        code=code,
                        new_price=close,
                        change_rate=pct_chg,
                        ups_downs=change,
                        volume=int(vol * 100) if vol and vol > 0 else None,  # 手转股
                        deal_amount=int(amount * 1000) if amount and amount > 0 else None,  # 千元转元
                        amplitude=amplitude,
                        turnoverrate=None,  # daily接口不返回换手率
                        open_price=open_price,
                        high_price=high,
                        low_price=low,
                        pre_close_price=pre_close,
                    )

                    db.add(stock_spot)
                    success_count += 1

                except Exception as e:
                    logger.warning(f"保存股票 {row.get('ts_code', 'unknown')} 实时数据失败: {e}")
                    error_count += 1
                    continue

            db.commit()
            logger.info(f"实时行情数据保存完成: 成功 {success_count} 条，失败 {error_count} 条")

            result["success_count"] = success_count
            result["error_count"] = error_count
            result["log_detail"] = f"实时行情数据: 成功{success_count}条, 失败{error_count}条"

        except Exception as e:
            logger.error(f"获取实时行情数据失败: {e}", exc_info=True)
            result["error_count"] = 1
            result["log_detail"] = f"任务执行失败: {str(e)}"
            raise

        return result