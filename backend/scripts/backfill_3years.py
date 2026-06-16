"""一次性回补脚本：补到约 3 年前。

用法：cd backend && python scripts/backfill_3years.py
说明：复用 BackfillService，按交易日逐日拉全市场（每日1次 Tushare 调用），
约 600+ 次调用；进度见 backend/data/logs/backfill.log。
任务在后台线程执行，状态可经 BackfillService.get_task(task_id) 查询，
或在前端「系统设置 → 历史数据回补」页面查看。
"""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal
from app.services.backfill import BackfillService


def main(years: int = 3) -> None:
    db = SessionLocal()
    try:
        end = date.today()
        start = end - timedelta(days=years * 365)
        service = BackfillService()
        task_id = service.create_task(start_date=start, end_date=end)
        print(f"回补任务已创建: {task_id}")
        print(f"区间: {start} ~ {end}")
        print("进度日志: backend/data/logs/backfill.log")
        print("状态查询: service.get_task(task_id) 或 前端「系统设置 → 历史数据回补」")
    finally:
        db.close()


if __name__ == "__main__":
    main()
