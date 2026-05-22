#!/usr/bin/env python
"""
当日实时行情数据更新脚本
获取全市场实时行情并保存到数据库
用法: python scripts/fetch_realtime.py
"""
import os
import sys
import django
from datetime import date

# 设置 Django 环境
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stock_project.settings')
django.setup()

import logging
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


def map_realtime_data(df, trade_date: date) -> list:
    """
    将 DataFrame 数据映射到 StockSpot 模型实例

    :param df: Tushare 实时行情 DataFrame
    :param trade_date: 交易日期
    :return: StockSpot 实例列表
    """
    stock_spots = []
    seen_codes = set()  # 用于去重

    for _, row in df.iterrows():
        try:
            # 字段映射
            code = row.get('code', '')

            # 跳过重复的股票代码
            if code in seen_codes:
                continue
            seen_codes.add(code)

            close = row.get('close')
            pct_chg = row.get('pct_chg')  # rt_k 接口可能没有此字段
            change = row.get('change')  # rt_k 接口可能没有此字段
            vol = row.get('vol')
            amount = row.get('amount')
            open_price = row.get('open')
            high = row.get('high')
            low = row.get('low')
            pre_close = row.get('pre_close')

            # 计算涨跌额和涨跌幅（如果 rt_k 接口没有提供）
            if change is None and close is not None and pre_close is not None and pre_close != 0:
                change = round(close - pre_close, 3)
            if pct_chg is None and change is not None and pre_close is not None and pre_close != 0:
                pct_chg = round(change / pre_close * 100, 2)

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
                turnoverrate=None,  # rt_k 接口不返回换手率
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


def main():
    """主函数: 获取并保存当日实时行情数据"""
    today = date.today()
    logging.info(f"开始获取 {today} 实时行情数据...")

    try:
        # 获取 Token 并初始化 Fetcher
        token = get_token()
        fetcher = TushareFetcher(token)

        # 获取实时行情
        df = fetcher.get_realtime_quote()

        if df.empty:
            logging.warning("实时行情数据为空")
            return

        logging.info(f"获取到 {len(df)} 只股票的实时数据")

        # 显示 DataFrame 列名（调试用）
        logging.info(f"DataFrame 列名: {list(df.columns)}")

        # 显示前5条示例数据
        sample_cols = ['code', 'name', 'close', 'pct_chg', 'vol', 'amount']
        available_cols = [col for col in sample_cols if col in df.columns]
        if available_cols:
            sample = df[available_cols].head(5)
            logging.info(f"示例数据:\n{sample.to_string()}")

        # 映射数据到模型
        stock_spots = map_realtime_data(df, today)
        logging.info(f"成功映射 {len(stock_spots)} 条数据")

        # 使用事务删除旧数据并批量插入新数据
        with transaction.atomic():
            # 删除当日旧数据
            deleted_count, _ = StockSpot.objects.filter(date=today).delete()
            if deleted_count > 0:
                logging.info(f"已删除 {deleted_count} 条旧数据")

            # 批量创建新数据
            if stock_spots:
                # 使用 bulk_create 批量插入
                created_objs = StockSpot.objects.bulk_create(stock_spots, batch_size=500)
                logging.info(f"成功保存 {len(created_objs)} 条新数据")

        # 统计信息
        logging.info(f"=== 数据统计 ===")
        logging.info(f"日期: {today}")
        logging.info(f"总记录数: {len(stock_spots)}")

        # 涨跌统计
        if stock_spots:
            up_count = sum(1 for s in stock_spots if s.change_rate and s.change_rate > 0)
            down_count = sum(1 for s in stock_spots if s.change_rate and s.change_rate < 0)
            flat_count = sum(1 for s in stock_spots if s.change_rate and s.change_rate == 0)
            logging.info(f"上涨: {up_count}, 下跌: {down_count}, 平盘: {flat_count}")

        logging.info(f"实时行情数据更新完成")

    except Exception as e:
        logging.error(f"实时行情数据更新失败: {e}")
        raise


if __name__ == '__main__':
    main()