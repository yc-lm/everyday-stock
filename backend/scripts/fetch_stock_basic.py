#!/usr/bin/env python
"""
股票基础信息获取脚本
获取全部A股股票的基础信息并保存到 cn_stock_basic 表
用法: python scripts/fetch_stock_basic.py
"""
import os
import sys
import django

# 设置 Django 环境
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stock_project.settings')
django.setup()

import logging
from pathlib import Path
from datetime import datetime
from django.conf import settings
from django.db import transaction
from core.tushare_fetcher import TushareFetcher
from core.models import StockBasic

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


def get_token() -> str:
    """获取 Tushare Token"""
    token = os.environ.get('TUSHARE_TOKEN', '')
    if not token:
        token_file = Path(settings.BASE_DIR) / 'config' / 'tushare_token.txt'
        if token_file.exists():
            token = token_file.read_text().strip()
    if not token:
        raise ValueError("Tushare Token 未配置")
    return token


def map_stock_basic(df) -> list:
    """
    将 DataFrame 数据映射到 StockBasic 模型实例

    :param df: Tushare stock_basic 返回的 DataFrame
    :return: StockBasic 实例列表
    """
    stock_basics = []

    for _, row in df.iterrows():
        try:
            ts_code = row.get('ts_code', '')
            # 从 ts_code 提取 6 位股票代码
            code = ts_code.split('.')[0] if ts_code else row.get('symbol', '')

            # 处理上市日期
            list_date = None
            if row.get('list_date'):
                try:
                    list_date_str = str(row.get('list_date'))
                    if len(list_date_str) == 8:
                        list_date = datetime.strptime(list_date_str, '%Y%m%d').date()
                except ValueError:
                    pass

            # 处理退市日期
            delist_date = None
            if row.get('delist_date'):
                try:
                    delist_date_str = str(row.get('delist_date'))
                    if len(delist_date_str) == 8:
                        delist_date = datetime.strptime(delist_date_str, '%Y%m%d').date()
                except ValueError:
                    pass

            stock_basic = StockBasic(
                code=code,
                ts_code=ts_code,
                name=row.get('name', ''),
                fullname=row.get('fullname'),
                area=row.get('area'),
                industry=row.get('industry'),
                market=row.get('market'),
                exchange=row.get('exchange'),
                list_status=row.get('list_status'),
                list_date=list_date,
                delist_date=delist_date,
                is_hs=row.get('is_hs'),
            )

            stock_basics.append(stock_basic)

        except Exception as e:
            logging.warning(f"处理股票 {row.get('ts_code', 'unknown')} 数据出错: {e}")
            continue

    return stock_basics


def main():
    """主函数：获取股票基础信息并保存"""
    logging.info("开始获取股票基础信息...")

    try:
        token = get_token()
        fetcher = TushareFetcher(token)

        # 获取股票基础列表
        df = fetcher.get_stock_basic()

        if df.empty:
            logging.warning("股票基础列表为空")
            return

        logging.info(f"获取到 {len(df)} 只股票")

        # 映射数据
        stock_basics = map_stock_basic(df)
        logging.info(f"成功映射 {len(stock_basics)} 条数据")

        # 使用事务清空旧数据并批量插入新数据
        with transaction.atomic():
            # 清空旧数据
            deleted_count, _ = StockBasic.objects.all().delete()
            if deleted_count > 0:
                logging.info(f"已删除 {deleted_count} 条旧数据")

            # 批量创建新数据
            if stock_basics:
                created_objs = StockBasic.objects.bulk_create(stock_basics, batch_size=500)
                logging.info(f"成功保存 {len(created_objs)} 条新数据")

        # 统计信息
        logging.info("=== 数据统计 ===")

        # 市场分布
        if stock_basics:
            market_counts = {}
            for s in stock_basics:
                market = s.market or '未知'
                market_counts[market] = market_counts.get(market, 0) + 1
            logging.info(f"市场分布: {market_counts}")

        logging.info("股票基础信息获取完成")

    except Exception as e:
        logging.error(f"获取股票基础信息失败: {e}")
        raise


if __name__ == '__main__':
    main()