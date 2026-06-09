#!/usr/bin/env python
"""
历史日线数据回补脚本
按日期循环获取历史日线数据并保存到数据库

用法:
    python scripts/fetch_history.py                      # 默认回补近30天
    python scripts/fetch_history.py 2025-05-21           # 回补指定日期到今天
    python scripts/fetch_history.py 2025-05-21 2026-05-21 # 回补指定区间
"""
import os
import sys
import logging
import argparse
from datetime import date, timedelta, datetime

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


def parse_date(date_str: str) -> date:
    """解析日期字符串"""
    try:
        return datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        raise argparse.ArgumentTypeError(f"日期格式错误: {date_str}")


def fetch_and_save_daily(service: TushareService, db, trade_date: date) -> int:
    """
    获取并保存单个交易日的历史数据
    :return: 保存的记录数
    """
    trade_date_str = trade_date.strftime('%Y%m%d')
    df = service.get_daily_quote(trade_date_str)

    if df is None or df.empty:
        return 0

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

        if change is None and close is not None and pre_close is not None and pre_close != 0:
            change = round(close - pre_close, 3)
        if pct_chg is None and change is not None and pre_close is not None and pre_close != 0:
            pct_chg = round(change / pre_close * 100, 2)

        high = row.get('high')
        low = row.get('low')
        amplitude = None
        if high is not None and low is not None and pre_close and pre_close != 0:
            amplitude = round((high - low) / pre_close * 100, 2)

        records.append(StockSpot(
            date=trade_date,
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

    if not records:
        return 0

    # 删除当日旧数据
    db.query(StockSpot).filter(StockSpot.date == trade_date).delete()
    db.bulk_save_objects(records)

    return len(records)


def main():
    """主函数: 历史数据回补"""
    parser = argparse.ArgumentParser(description='历史日线数据回补脚本')
    parser.add_argument('start_date', nargs='?', type=parse_date,
                        help='开始日期 (YYYY-MM-DD)，默认近30天')
    parser.add_argument('end_date', nargs='?', type=parse_date,
                        help='结束日期 (YYYY-MM-DD)，默认今天')
    args = parser.parse_args()

    end_date = args.end_date or date.today()
    if args.start_date:
        start_date = args.start_date
    else:
        start_date = end_date - timedelta(days=30)

    logging.info(f"=== 历史数据回补开始 ===")
    logging.info(f"日期范围: {start_date} 至 {end_date}")

    try:
        service = TushareService()

        # 获取交易日历
        logging.info("获取交易日历...")
        trade_dates = service.get_trade_calendar(start_date, end_date)

        if not trade_dates:
            logging.warning("交易日历为空，无法继续")
            return

        sorted_dates = sorted(trade_dates)
        total_days = len(sorted_dates)
        success_count = 0
        total_records = 0

        logging.info(f"共 {total_days} 个交易日")

        db = SessionLocal()
        try:
            for i, date_str in enumerate(sorted_dates, 1):
                try:
                    current_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                    saved_count = fetch_and_save_daily(service, db, current_date)

                    if saved_count > 0:
                        success_count += 1
                        total_records += saved_count

                    # 每10个交易日提交一次
                    if i % 10 == 0:
                        db.commit()
                        logging.info(f"[{i}/{total_days}] 已提交, 累计 {total_records} 条记录")

                except Exception as e:
                    db.rollback()
                    logging.error(f"处理日期 {date_str} 失败: {e}")
                    continue

            # 最终提交
            db.commit()

        except Exception as e:
            db.rollback()
            logging.error(f"数据库操作失败: {e}")
            raise
        finally:
            db.close()

        logging.info(f"=== 回补完成 ===")
        logging.info(f"总交易日: {total_days}, 成功: {success_count}, 总记录: {total_records}")

    except Exception as e:
        logging.error(f"历史数据回补失败: {e}")
        raise


if __name__ == '__main__':
    main()
