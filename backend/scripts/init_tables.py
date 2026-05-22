"""初始化数据库表脚本"""
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import engine, Base
from app.models import StockBasic, StockSpot, StockDailyBasic, StockIndicator, JobLog
import logging

logging.basicConfig(level=logging.INFO)


def init_tables():
    """创建所有数据库表"""
    logging.info("开始创建数据库表...")

    try:
        # 创建所有表
        Base.metadata.create_all(bind=engine)

        logging.info("数据库表创建成功")

        # 检查表是否创建
        from sqlalchemy import inspect
        inspector = inspect(engine)
        tables = inspector.get_table_names()

        logging.info(f"当前数据库表: {tables}")

        required_tables = [
            'cn_stock_basic',
            'cn_stock_spot',
            'cn_stock_daily_basic',
            'cn_stock_indicators',
            'cn_job_logs'
        ]

        for table in required_tables:
            if table in tables:
                logging.info(f"✓ 表 {table} 已创建")
            else:
                logging.warning(f"✗ 表 {table} 创建失败")

    except Exception as e:
        logging.error(f"创建数据库表失败: {e}")
        raise


if __name__ == '__main__':
    init_tables()