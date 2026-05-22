"""
根据节假日配置文件更新交易日历

用法:
    python scripts/update_holidays.py

配置文件: backend/config/holidays.yaml
"""
import yaml
from datetime import date
from pathlib import Path

from app.database import SessionLocal
from app.models import TradeCalendar


def load_holidays_config():
    """加载节假日配置文件"""
    config_file = Path(__file__).parent.parent / "config" / "holidays.yaml"

    if not config_file.exists():
        raise FileNotFoundError(f"配置文件不存在: {config_file}")

    with open(config_file, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    return config


def update_trade_calendar():
    """更新交易日历"""
    print("=== 更新交易日历（节假日配置） ===")
    print()

    # 加载配置
    config = load_holidays_config()
    print(f"已加载配置文件: {len(config)} 年")

    session = SessionLocal()

    total_updated = 0

    for year, holidays in config.items():
        print(f"\n处理 {year} 年:")

        year_updated = 0

        for holiday_name, dates in holidays.items():
            print(f"  {holiday_name}: {len(dates)} 天")

            for date_str in dates:
                try:
                    holiday_date = date.fromisoformat(date_str)

                    # 查询记录
                    cal = session.query(TradeCalendar).filter_by(
                        date=holiday_date,
                        exchange="SSE"
                    ).first()

                    if cal:
                        if cal.is_open == 1:
                            # 从交易日改为休市
                            cal.is_open = 0
                            year_updated += 1
                            print(f"    [OK] {date_str} 改为休市")
                    else:
                        # 如果记录不存在，创建一条
                        cal = TradeCalendar(
                            date=holiday_date,
                            exchange="SSE",
                            is_open=0
                        )
                        session.add(cal)
                        year_updated += 1
                        print(f"    [OK] {date_str} 新增休市记录")

                except Exception as e:
                    print(f"    [ERR] {date_str} 处理失败: {e}")

        print(f"  {year} 年更新 {year_updated} 条")
        total_updated += year_updated

    session.commit()
    session.close()

    print()
    print(f"=== 完成: 共更新 {total_updated} 条记录 ===")
    print()
    print("建议:")
    print("  1. 重新验证历史数据回补任务")
    print("  2. 检查交易日历统计是否准确")
    print("  3. 每年春节前更新配置文件")


if __name__ == "__main__":
    update_trade_calendar()