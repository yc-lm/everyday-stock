#!/usr/bin/env python
"""
当日实时行情数据更新脚本
获取全市场实时行情并保存到数据库
用法: python scripts/fetch_realtime.py
"""
import os
import sys
import logging
from datetime import date

# 添加项目根目录到 sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

from app.database import SessionLocal
from app.services.tushare import TushareService
from app.models.stock import StockSpot


def main():
    """主函数: 获取并保存当日实时行情数据"""
    today = date.today()
    logging.info(f"开始获取 {today} 实时行情数据...")

    try:
        service = TushareService()

        # 获取日线行情（当日）
        trade_date_str = today.strftime('%Y%m%d')
        df = service.get_daily_quote(trade_date_str)

        if df is None or df.empty:
            logging.warning("当日行情数据为空（可能非交易日或数据未更新）")
            return

        logging.info(f"获取到 {len(df)} 只股票的数据")

        db = SessionLocal()
        try:
            # 删除当日旧数据
            deleted = db.query(StockSpot).filter(StockSpot.date == today).delete()
            if deleted > 0:
                logging.info(f"已删除 {deleted} 条旧数据")

            # 批量插入
            records = []
            seen_codes = set()
            for _, row in df.iterrows():
                ts_code = row.get('ts_code', '')
                code = ts_code.split('.')[0] if ts_code else row.get('code', '')

                if code in seen_codes:
                    continue
                seen_codes.add(code)

                close = row.get('close')
                pre_close = row.get('pre_close')
                change = row.get('change')
                pct_chg = row.get('pct_chg')

                # 计算涨跌额和涨跌幅
                if change is None and close is not None and pre_close is not None and pre_close != 0:
                    change = round(close - pre_close, 3)
                if pct_chg is None and change is not None and pre_close is not None and pre_close != 0:
                    pct_chg = round(change / pre_close * 100, 2)

                # 计算振幅
                amplitude = None
                high = row.get('high')
                low = row.get('low')
                if high is not None and low is not None and pre_close and pre_close != 0:
                    amplitude = round((high - low) / pre_close * 100, 2)

                records.append(StockSpot(
                    date=today,
                    code=code,
                    new_price=close,
                    change_rate=pct_chg,
                    ups_downs=change,
                    volume=int(row.get('vol', 0) * 100) if row.get('vol') and row.get('vol') > 0 else None,  # 手转股
                    deal_amount=int(row.get('amount', 0) * 1000) if row.get('amount') and row.get('amount') > 0 else None,  # 千元转元
                    amplitude=amplitude,
                    turnoverrate=None,
                    open_price=row.get('open'),
                    high_price=high,
                    low_price=low,
                    pre_close_price=pre_close,
                ))

            db.bulk_save_objects(records)
            db.commit()
            logging.info(f"成功保存 {len(records)} 条数据")

            # 涨跌统计
            up_count = sum(1 for r in records if r.change_rate and r.change_rate > 0)
            down_count = sum(1 for r in records if r.change_rate and r.change_rate < 0)
            flat_count = sum(1 for r in records if r.change_rate and r.change_rate == 0)
            logging.info(f"上涨: {up_count}, 下跌: {down_count}, 平盘: {flat_count}")

        except Exception as e:
            db.rollback()
            logging.error(f"数据库操作失败: {e}")
            raise
        finally:
            db.close()

        logging.info("实时行情数据更新完成")

    except Exception as e:
        logging.error(f"实时行情数据更新失败: {e}")
        raise


if __name__ == '__main__':
    main()
