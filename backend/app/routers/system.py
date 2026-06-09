"""系统设置相关 API 路由"""
from datetime import date, datetime, timedelta
from typing import List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
import logging

from app.database import get_db
from app.schemas.system import (
    BackfillTaskCreate,
    BackfillTaskResponse,
    BackfillTaskListResponse,
)
from app.services.backfill import backfill_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/system", tags=["系统设置"])


# ========== 历史数据回补 ==========

@router.post("/backfill/create", response_model=dict)
async def create_backfill_task(
    task_create: BackfillTaskCreate,
    db: Session = Depends(get_db)
):
    """
    创建历史数据回补任务

    返回任务ID，后台异步执行
    """
    # 验证日期范围
    if task_create.start_date > task_create.end_date:
        raise HTTPException(status_code=400, detail="开始日期不能晚于结束日期")

    if task_create.start_date > date.today():
        raise HTTPException(status_code=400, detail="开始日期不能是未来日期")

    # 创建任务
    task_id = backfill_service.create_task(
        task_create.start_date,
        task_create.end_date
    )

    return {
        "code": 0,
        "message": "success",
        "data": {
            "task_id": task_id,
            "start_date": task_create.start_date.isoformat(),
            "end_date": task_create.end_date.isoformat(),
        }
    }


@router.get("/backfill/list", response_model=dict)
async def get_backfill_tasks(db: Session = Depends(get_db)):
    """
    获取所有回补任务列表
    """
    tasks = backfill_service.get_all_tasks()

    return {
        "code": 0,
        "message": "success",
        "data": {
            "total": len(tasks),
            "list": tasks
        }
    }


@router.get("/backfill/{task_id}", response_model=dict)
async def get_backfill_task(task_id: str, db: Session = Depends(get_db)):
    """
    获取单个任务详情（用于轮询进度）
    """
    task = backfill_service.get_task(task_id)

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    return {
        "code": 0,
        "message": "success",
        "data": task
    }


@router.post("/backfill/{task_id}/cancel", response_model=dict)
async def cancel_backfill_task(task_id: str, db: Session = Depends(get_db)):
    """
    取消回补任务
    """
    success = backfill_service.cancel_task(task_id)

    if not success:
        raise HTTPException(status_code=400, detail="无法取消任务")

    return {
        "code": 0,
        "message": "success",
        "data": {
            "task_id": task_id,
            "status": "cancelled"
        }
    }


@router.post("/backfill/{task_id}/retry", response_model=dict)
async def retry_backfill_task(task_id: str, db: Session = Depends(get_db)):
    """
    重试失败的任务
    """
    task = backfill_service.get_task(task_id)

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    if task["status"] != "failed":
        raise HTTPException(status_code=400, detail="只能重试失败的任务")

    # 重新执行任务
    from datetime import date
    start_date = date.fromisoformat(task["start_date"])
    end_date = date.fromisoformat(task["end_date"])

    new_task_id = backfill_service.create_task(start_date, end_date)

    return {
        "code": 0,
        "message": "success",
        "data": {
            "task_id": new_task_id,
            "original_task_id": task_id,
            "status": "pending"
        }
    }


@router.post("/backfill/delete-all", response_model=dict)
async def delete_all_backfill_tasks(db: Session = Depends(get_db)):
    """
    删除所有回补任务记录
    """
    count = backfill_service.delete_all_tasks()

    return {
        "code": 0,
        "message": "success",
        "data": {
            "deleted_count": count
        }
    }


@router.delete("/backfill/{task_id}", response_model=dict)
async def delete_backfill_task(task_id: str, db: Session = Depends(get_db)):
    """
    删除回补任务记录
    """
    success = backfill_service.delete_task(task_id)

    if not success:
        raise HTTPException(status_code=404, detail="任务不存在")

    return {
        "code": 0,
        "message": "success",
        "data": {
            "task_id": task_id,
            "deleted": True
        }
    }


@router.get("/backfill/{task_id}/validate", response_model=dict)
async def validate_backfill_data(task_id: str, db: Session = Depends(get_db)):
    """
    验证任务数据完整性

    返回每个交易日的数据总数
    """
    task = backfill_service.get_task(task_id)

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    from datetime import date
    from sqlalchemy import func
    from app.models import StockSpot, TradeCalendar, StockBasic

    start_date = date.fromisoformat(task["start_date"])
    end_date = date.fromisoformat(task["end_date"])

    # 初始化交易日列表和日历来源标记
    trade_dates = []
    calendar_source = "unknown"

    # 优先从数据库获取交易日历
    any_cal = db.query(TradeCalendar.date).filter(
        TradeCalendar.date >= start_date,
        TradeCalendar.date <= end_date,
        TradeCalendar.exchange == "SSE",
    ).first()

    if any_cal:
        # DB有数据，使用节假日过滤工作日
        holidays = db.query(TradeCalendar.date).filter(
            TradeCalendar.date >= start_date,
            TradeCalendar.date <= end_date,
            TradeCalendar.exchange == "SSE",
            TradeCalendar.is_open == 0
        ).all()
        holiday_dates = set(h[0] for h in holidays)

        current = start_date
        while current <= end_date:
            if current.weekday() < 5 and current not in holiday_dates:
                trade_dates.append(current.isoformat())
            current += timedelta(days=1)
        calendar_source = "database"
        logger.info(f"验证使用DB交易日历: {len(trade_dates)} 天, 节假日 {len(holiday_dates)} 天")
    else:
        # DB无数据，fallback到Tushare API
        logger.warning("TradeCalendar表无数据，使用Tushare API获取交易日")
        try:
            from app.services.tushare import TushareService
            tushare = TushareService()
            api_trade_dates = tushare.get_trade_calendar(start_date, end_date)
            if api_trade_dates:
                trade_dates = api_trade_dates
                calendar_source = "api_fallback"
                logger.info(f"验证使用API交易日历: {len(trade_dates)} 天")
            else:
                calendar_source = "weekday_estimate"
                logger.warning("API也未返回交易日历，使用工作日估算")
        except Exception as e:
            calendar_source = "weekday_estimate"
            logger.error(f"获取API交易日历失败: {e}，使用工作日估算")

        # fallback: 简单工作日估算
        if not trade_dates:
            current = start_date
            while current <= end_date:
                if current.weekday() < 5:
                    trade_dates.append(current.isoformat())
                current += timedelta(days=1)

    # 查询每个日期的数据数量
    validation_results = []

    # 动态阈值：获取当前股票总数
    total_stock_count = db.query(StockBasic).count()
    min_expected_count = int(total_stock_count * 0.95) if total_stock_count > 0 else 5000

    for trade_date_str in trade_dates:
        trade_date = date.fromisoformat(trade_date_str)

        count = db.query(func.count(StockSpot.code)).filter(
            StockSpot.date == trade_date
        ).scalar() or 0

        validation_results.append({
            "date": trade_date_str,
            "count": count,
            "status": "complete" if count >= min_expected_count else "incomplete" if count > 0 else "missing"
        })

    # 统计汇总
    total_dates = len(validation_results)
    complete_dates = len([r for r in validation_results if r["status"] == "complete"])
    incomplete_dates = len([r for r in validation_results if r["status"] == "incomplete"])
    missing_dates = len([r for r in validation_results if r["status"] == "missing"])

    return {
        "code": 0,
        "message": "success",
        "data": {
            "task_id": task_id,
            "calendar_source": calendar_source,
            "summary": {
                "total_dates": total_dates,
                "complete_dates": complete_dates,
                "incomplete_dates": incomplete_dates,
                "missing_dates": missing_dates,
                "completeness_rate": round(complete_dates / total_dates * 100, 2) if total_dates > 0 else 0
            },
            "details": validation_results
        }
    }