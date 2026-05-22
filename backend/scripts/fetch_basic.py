#!/usr/bin/env python
"""
股票基础信息获取脚本
获取全部A股股票的基础信息(代码、名称、上市日期等)
用法:python scripts/fetch_basic.py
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
from django.conf import settings
from core.tushare_fetcher import TushareFetcher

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


def main():
    """主函数:获取股票基础信息"""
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

        # 显示前5条示例数据
        sample = df[['code', 'name', 'industry', 'market']].head(5)
        logging.info(f"示例数据:\n{sample.to_string()}")

        # 输出市场分布统计
        if 'market' in df.columns:
            market_counts = df['market'].value_counts()
            logging.info(f"市场分布:\n{market_counts.to_string()}")

        logging.info("股票基础信息获取完成")

    except Exception as e:
        logging.error(f"获取股票基础信息失败: {e}")
        raise


if __name__ == '__main__':
    main()