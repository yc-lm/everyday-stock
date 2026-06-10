"""
数据库迁移脚本：为 cn_stock_indicators 表添加新的技术指标列。
- 自动检测已有列，跳过已存在的列
- 所有新列均为 FLOAT 类型
"""

import sys
import os

# 确保可以导入 app 模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pymysql
from app.config import settings

# 新增列定义：(column_name, comment)
NEW_COLUMNS = [
    ("ma50", "50日均线"),
    ("ma200", "200日均线"),
    ("wr_14", "14日威廉指标"),
    ("cci_84", "CCI(84)"),
    ("pdi", "+DI"),
    ("mdi", "-DI"),
    ("dx", "DX"),
    ("adx", "ADX"),
    ("adxr", "ADXR"),
    ("cr", "CR"),
    ("cr_ma1", "CR-MA1(5)"),
    ("cr_ma2", "CR-MA2(10)"),
    ("cr_ma3", "CR-MA3(20)"),
    ("vr", "VR"),
    ("vr_ma", "VR均线(6)"),
    ("roc", "ROC(12)"),
    ("roc_ma", "ROC均线(6)"),
    ("roc_ema", "ROC的EMA(9)"),
    ("dma", "DMA"),
    ("dma_ma", "DMA均线(10)"),
    ("trix", "TRIX(12)"),
    ("trix_ma", "TRIX均线(20)"),
    ("tema", "三重指数移动平均(14)"),
    ("sar", "抛物线指标"),
    ("psy", "PSY(12)"),
    ("psy_ma", "PSY均线(6)"),
    ("br", "BR"),
    ("ar", "AR"),
    ("emv", "EMV(14)"),
    ("emv_ma", "EMV均线(9)"),
    ("bias_6", "BIAS(6)"),
    ("bias_12", "BIAS(12)"),
    ("bias_24", "BIAS(24)"),
    ("mfi", "MFI(14)"),
    ("mfi_ma", "MFI均线(6)"),
    ("vwma", "VWMA(14)"),
    ("mvwma", "MVWMA(6)"),
    ("ppo", "PPO"),
    ("ppo_signal", "PPO信号线"),
    ("ppo_hist", "PPO柱状"),
    ("wt1", "WT1"),
    ("wt2", "WT2"),
    ("supertrend_ub", "Supertrend上轨"),
    ("supertrend", "Supertrend"),
    ("supertrend_lb", "Supertrend下轨"),
    ("dpo", "DPO"),
    ("dpo_ma", "DPO均线(6)"),
    ("vhf", "VHF(28)"),
    ("rvi", "RVI"),
    ("rvi_signal", "RVI信号线"),
    ("fi", "FI"),
    ("force_2", "FI-EMA(2)"),
    ("force_13", "FI-EMA(13)"),
    ("ene_ue", "ENE上轨"),
    ("ene", "ENE中轨"),
    ("ene_le", "ENE下轨"),
    ("stochrsi_k", "StochRSI-K"),
    ("stochrsi_d", "StochRSI-D"),
]

TABLE_NAME = "cn_stock_indicators"


def main():
    conn = pymysql.connect(
        host=settings.db_host,
        port=settings.db_port,
        user=settings.db_user,
        password=settings.db_password,
        database=settings.db_name,
    )
    try:
        with conn.cursor() as cursor:
            # 获取已有列
            cursor.execute(f"SHOW COLUMNS FROM {TABLE_NAME}")
            existing = {row[0] for row in cursor.fetchall()}
            print(f"已有列数量: {len(existing)}")

            added = 0
            skipped = 0
            for col_name, comment in NEW_COLUMNS:
                if col_name in existing:
                    print(f"  跳过(已存在): {col_name}")
                    skipped += 1
                    continue
                sql = f"ALTER TABLE {TABLE_NAME} ADD COLUMN `{col_name}` FLOAT COMMENT '{comment}'"
                cursor.execute(sql)
                print(f"  添加: {col_name} -- {comment}")
                added += 1

            conn.commit()
            print(f"\n完成: 新增 {added} 列, 跳过 {skipped} 列")

            # 验证
            cursor.execute(f"SHOW COLUMNS FROM {TABLE_NAME}")
            print(f"当前总列数: {cursor.rowcount}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
