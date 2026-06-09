#!/usr/bin/env python
"""
股票基础信息获取脚本
获取全部A股股票的基础信息并保存到 cn_stock_basic 表
用法: python scripts/fetch_stock_basic.py
"""
import os
import sys
import logging
import math
from datetime import datetime

# 添加项目根目录到 sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

from app.database import SessionLocal
from app.services.tushare import TushareService
from app.models.stock import StockBasic


def safe_str(val):
    """将 NaN 转为 None，其他值原样返回"""
    if val is None:
        return None
    if isinstance(val, float) and math.isnan(val):
        return None
    return val


def main():
    """主函数：获取股票基础信息并保存"""
    logging.info("开始获取股票基础信息...")

    try:
        service = TushareService()

        # 获取股票基础列表
        df = service.pro.stock_basic(
            exchange='',
            list_status='L',
            fields='ts_code,symbol,name,fullname,area,industry,market,exchange,list_status,list_date,delist_date,is_hs'
        )

        if df is None or df.empty:
            logging.warning("股票基础列表为空")
            return

        logging.info(f"获取到 {len(df)} 只股票")

        db = SessionLocal()
        try:
            # 清空旧数据
            deleted = db.query(StockBasic).delete()
            if deleted > 0:
                logging.info(f"已删除 {deleted} 条旧数据")

            # 批量插入
            records = []
            for _, row in df.iterrows():
                ts_code = row.get('ts_code', '')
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

                records.append(StockBasic(
                    code=code,
                    ts_code=ts_code,
                    name=safe_str(row.get('name', '')) or '',
                    fullname=safe_str(row.get('fullname')),
                    area=safe_str(row.get('area')),
                    industry=safe_str(row.get('industry')),
                    market=safe_str(row.get('market')),
                    exchange=safe_str(row.get('exchange')),
                    list_status=safe_str(row.get('list_status')),
                    list_date=list_date,
                    delist_date=delist_date,
                    is_hs=safe_str(row.get('is_hs')),
                ))

            db.bulk_save_objects(records)
            db.commit()
            logging.info(f"成功保存 {len(records)} 条数据")

            # 统计
            market_counts = {}
            for r in records:
                market = r.market or '未知'
                market_counts[market] = market_counts.get(market, 0) + 1
            logging.info(f"市场分布: {market_counts}")

        except Exception as e:
            db.rollback()
            logging.error(f"数据库操作失败: {e}")
            raise
        finally:
            db.close()

        logging.info("股票基础信息获取完成")

    except Exception as e:
        logging.error(f"获取股票基础信息失败: {e}")
        raise


if __name__ == '__main__':
    main()
