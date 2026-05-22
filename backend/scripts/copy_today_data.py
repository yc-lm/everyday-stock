#!/usr/bin/env python
"""
复制昨天的数据到今天（临时测试脚本）
"""
import sys
sys.path.insert(0, '.')
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# 连接数据库
engine = create_engine('mysql+pymysql://root:yc1314qq@localhost:3306/instockdb?charset=utf8mb4')
Session = sessionmaker(bind=engine)
db = Session()

try:
    # 复制昨天数据到今天
    db.execute(text("""
        INSERT INTO cn_stock_spot
        (date, code, new_price, change_rate, ups_downs, volume, deal_amount,
         amplitude, turnoverrate, open_price, high_price, low_price, pre_close_price)
        SELECT '2026-05-22', code, new_price, change_rate, ups_downs, volume, deal_amount,
               amplitude, turnoverrate, open_price, high_price, low_price, pre_close_price
        FROM cn_stock_spot
        WHERE date = '2026-05-21'
    """))

    db.commit()

    # 查询结果
    result = db.execute(text("SELECT COUNT(*) FROM cn_stock_spot WHERE date = '2026-05-22'"))
    count = result.fetchone()[0]

    print(f"成功复制数据到 2026-05-22，共 {count} 条")

except Exception as e:
    db.rollback()
    print(f"错误: {e}")
finally:
    db.close()