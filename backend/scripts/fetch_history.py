#!/usr/bin/env python
"""
历史日线数据回补脚本
按日期循环获取历史日线数据并保存到数据库

用法:
    python scripts/fetch_history.py                      # 默认回补近3年
    python scripts/fetch_history.py 2023-05-21           # 回补指定日期到今天
    python scripts/fetch_history.py 2023-05-21 2024-05-21 # 回补指定区间
"""
import os
import sys
import django
from datetime import date, timedelta, datetime

# 设置 Django 环境
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stock_project.settings')
django.setup()

import logging
import argparse
from pathlib import Path
from django.conf import settings
from django.db import transaction
from django.core.exceptions import ValidationError
from core.tushare_fetcher import TushareFetcher
from core.models import StockSpot

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


def get_token() -> str:
    """获取 Tushare Token"""
    # 优先从环境变量获取
    token = os.environ.get('TUSHARE_TOKEN', '')

    # 其次从配置文件获取
    if not token:
        token_file = Path(settings.BASE_DIR) / 'config' / 'tushare_token.txt'
        if token_file.exists():
            token = token_file.read_text().strip()

    if not token:
        raise ValueError("Tushare Token 未配置,请设置环境变量 TUSHARE_TOKEN 或配置文件")

    return token


def parse_date(date_str: str) -> date:
    """
    解析日期字符串

    :param date_str: 日期字符串，格式 YYYY-MM-DD
    :return: date 对象
    """
    try:
        return datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        raise argparse.ArgumentTypeError(f"日期格式错误: {date_str}，请使用 YYYY-MM-DD 格式")


def map_daily_data(df, trade_date: date) -> list:
    """
    将日线数据 DataFrame 映射到 StockSpot 模型实例

    :param df: Tushare 日线数据 DataFrame
    :param trade_date: 交易日期
    :return: StockSpot 实例列表
    """
    stock_spots = []

    for _, row in df.iterrows():
        try:
            # 字段映射
            code = row.get('code', '')

            # 从 DataFrame 获取字段
            open_price = row.get('open')
            close = row.get('close')
            high = row.get('high')
            low = row.get('low')
            pre_close = row.get('pre_close')
            change = row.get('change')
            pct_chg = row.get('pct_chg')
            vol = row.get('vol')      # 已由 fetcher 转换为股
            amount = row.get('amount')  # 已由 fetcher 转换为元

            # 计算振幅 (high - low) / pre_close * 100
            amplitude = None
            if high is not None and low is not None and pre_close and pre_close != 0:
                amplitude = round((high - low) / pre_close * 100, 2)

            # 创建模型实例（name字段已移除，通过cn_stock_basic表获取）
            stock_spot = StockSpot(
                date=trade_date,
                code=code,
                new_price=close,
                change_rate=pct_chg,
                ups_downs=change,
                volume=int(vol) if vol and vol > 0 else None,
                deal_amount=int(amount) if amount and amount > 0 else None,
                amplitude=amplitude,
                turnoverrate=None,  # daily 接口不返回换手率
                open_price=open_price,
                high_price=high,
                low_price=low,
                pre_close_price=pre_close,
            )

            stock_spots.append(stock_spot)

        except Exception as e:
            logging.warning(f"处理股票 {row.get('code', 'unknown')} 数据时出错: {e}")
            continue

    return stock_spots


def fetch_and_save_daily(fetcher: TushareFetcher, trade_date: date) -> int:
    """
    获取并保存单个交易日的历史数据

    :param fetcher: TushareFetcher 实例
    :param trade_date: 交易日期
    :return: 保存的记录数
    """
    # 格式化日期为 YYYYMMDD
    trade_date_str = trade_date.strftime('%Y%m%d')

    # 获取日线数据
    df = fetcher.get_daily_quote(trade_date_str)

    if df.empty:
        logging.warning(f"日期 {trade_date} 日线数据为空")
        return 0

    # 映射数据
    stock_spots = map_daily_data(df, trade_date)

    if not stock_spots:
        logging.warning(f"日期 {trade_date} 映射后数据为空")
        return 0

    # 使用事务删除旧数据并批量插入新数据
    with transaction.atomic():
        # 删除当日旧数据
        deleted_count, _ = StockSpot.objects.filter(date=trade_date).delete()
        if deleted_count > 0:
            logging.debug(f"日期 {trade_date} 已删除 {deleted_count} 条旧数据")

        # 批量创建新数据
        created_objs = StockSpot.objects.bulk_create(stock_spots, batch_size=500)

    return len(created_objs)


def main():
    """主函数: 历史数据回补"""
    # 解析命令行参数
    parser = argparse.ArgumentParser(description='历史日线数据回补脚本')
    parser.add_argument('start_date', nargs='?', type=parse_date,
                        help='开始日期 (YYYY-MM-DD)，默认近3年')
    parser.add_argument('end_date', nargs='?', type=parse_date,
                        help='结束日期 (YYYY-MM-DD)，默认今天')
    args = parser.parse_args()

    # 确定日期范围
    end_date = args.end_date or date.today()
    if args.start_date:
        start_date = args.start_date
    else:
        # 默认近3年
        start_date = end_date - timedelta(days=365 * 3)

    logging.info(f"=== 历史数据回补开始 ===")
    logging.info(f"日期范围: {start_date} 至 {end_date}")

    try:
        # 获取 Token 并初始化 Fetcher
        token = get_token()
        fetcher = TushareFetcher(token)

        # 获取交易日历
        logging.info("获取交易日历...")
        start_date_str = start_date.strftime('%Y%m%d')
        end_date_str = end_date.strftime('%Y%m%d')
        trade_dates = fetcher.get_trade_calendar(start_date_str, end_date_str)

        if not trade_dates:
            logging.warning("交易日历为空，无法继续")
            return

        logging.info(f"获取到 {len(trade_dates)} 个交易日")

        # 按日期循环获取数据
        # 将交易日排序（从早到晚）
        sorted_dates = sorted(trade_dates)
        total_days = len(sorted_dates)
        success_count = 0
        total_records = 0

        logging.info(f"开始回补 {total_days} 个交易日数据...")

        for i, date_str in enumerate(sorted_dates, 1):
            try:
                # 解析日期
                current_date = datetime.strptime(date_str, '%Y-%m-%d').date()

                # 获取并保存数据
                saved_count = fetch_and_save_daily(fetcher, current_date)

                if saved_count > 0:
                    success_count += 1
                    total_records += saved_count

                # 输出进度
                progress = f"[{i}/{total_days}]"
                if saved_count > 0:
                    logging.info(f"{progress} {date_str}: 保存 {saved_count} 条记录")
                else:
                    logging.info(f"{progress} {date_str}: 无数据")

            except Exception as e:
                logging.error(f"处理日期 {date_str} 失败: {e}")
                continue

        # 统计信息
        logging.info(f"=== 回补完成 ===")
        logging.info(f"总交易日: {total_days}")
        logging.info(f"成功天数: {success_count}")
        logging.info(f"总记录数: {total_records}")

        # 数据库统计
        db_count = StockSpot.objects.filter(
            date__gte=start_date,
            date__lte=end_date
        ).count()
        logging.info(f"数据库记录数: {db_count}")

    except Exception as e:
        logging.error(f"历史数据回补失败: {e}")
        raise


if __name__ == '__main__':
    main()