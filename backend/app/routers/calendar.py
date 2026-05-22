"""交易日历管理 API 路由"""
from datetime import date
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import TradeCalendar
from app.schemas.calendar import (
    CalendarSyncRequest,
    CalendarQuery,
    TradeCalendarResponse,
    CalendarStats,
    CalendarSyncResponse,
)
from app.services.tushare import TushareService

router = APIRouter(prefix="/calendar", tags=["交易日历管理"])


@router.get("/list", response_model=dict)
async def get_calendar_list(
    year: int | None = None,
    exchange: str = "SSE",
    db: Session = Depends(get_db)
):
    """
    查询交易日历列表

    :param year: 年份（可选，不传则查询所有年份）
    :param exchange: 交易所（SSE上交所/SZSE深交所）
    """
    query = db.query(TradeCalendar).filter(TradeCalendar.exchange == exchange)

    if year:
        start_date = date(year, 1, 1)
        end_date = date(year, 12, 31)
        query = query.filter(TradeCalendar.date >= start_date, TradeCalendar.date <= end_date)

    calendars = query.order_by(TradeCalendar.date).all()

    return {
        "code": 0,
        "message": "success",
        "data": {
            "total": len(calendars),
            "list": [
                {
                    "date": c.date.isoformat(),
                    "exchange": c.exchange,
                    "is_open": c.is_open,
                    "pretrade_date": c.pretrade_date.isoformat() if c.pretrade_date else None,
                }
                for c in calendars
            ]
        }
    }


@router.get("/stats", response_model=dict)
async def get_calendar_stats(db: Session = Depends(get_db)):
    """
    获取已保存的交易日历统计（按年份汇总）
    """
    # 查询所有年份
    years = db.query(
        func.extract('year', TradeCalendar.date).label('year'),
        TradeCalendar.exchange
    ).distinct().order_by('year').all()

    stats = []
    for year_obj in years:
        year = int(year_obj.year)
        exchange = year_obj.exchange

        # 统计该年份的数据
        start_date = date(year, 1, 1)
        end_date = date(year, 12, 31)

        total_days = db.query(func.count(TradeCalendar.date)).filter(
            TradeCalendar.date >= start_date,
            TradeCalendar.date <= end_date,
            TradeCalendar.exchange == exchange
        ).scalar()

        trade_days = db.query(func.count(TradeCalendar.date)).filter(
            TradeCalendar.date >= start_date,
            TradeCalendar.date <= end_date,
            TradeCalendar.exchange == exchange,
            TradeCalendar.is_open == 1
        ).scalar()

        holiday_days = total_days - trade_days

        stats.append({
            "year": year,
            "exchange": exchange,
            "total_days": total_days,
            "trade_days": trade_days,
            "holiday_days": holiday_days,
        })

    return {
        "code": 0,
        "message": "success",
        "data": {
            "total": len(stats),
            "list": stats
        }
    }


@router.post("/sync", response_model=dict)
async def sync_calendar(
    sync_request: CalendarSyncRequest,
    exchange: str = "SSE",
    db: Session = Depends(get_db)
):
    """
    从Tushare同步交易日历数据

    :param sync_request: 同步请求（开始年份、结束年份）
    :param exchange: 交易所（SSE/SZSE）
    """
    if sync_request.start_year > sync_request.end_year:
        raise HTTPException(status_code=400, detail="开始年份不能大于结束年份")

    if sync_request.end_year - sync_request.start_year > 10:
        raise HTTPException(status_code=400, detail="年份范围不能超过10年")

    try:
        # 初始化Tushare服务
        tushare = TushareService()

        # 转换为日期格式
        start_date = date(sync_request.start_year, 1, 1)
        end_date = date(sync_request.end_year, 12, 31)

        # 调用Tushare接口获取交易日历
        import pandas as pd
        df = tushare.pro.trade_cal(
            exchange=exchange,
            start_date=start_date.strftime("%Y%m%d"),
            end_date=end_date.strftime("%Y%m%d")
        )

        if df is None or df.empty:
            return {
                "code": 1,
                "message": "Tushare返回空数据",
                "data": {
                    "success": False,
                    "synced_count": 0,
                    "year_range": f"{sync_request.start_year}-{sync_request.end_year}",
                    "error": "可能触发频率限制（1次/小时），请稍后重试"
                }
            }

        # 批量保存到数据库
        synced_count = 0
        for _, row in df.iterrows():
            try:
                cal_date = pd.to_datetime(row['cal_date']).date()
                pretrade_date = pd.to_datetime(row['pretrade_date']).date() if row.get('pretrade_date') else None

                # 使用merge避免重复插入
                calendar = db.query(TradeCalendar).filter_by(
                    date=cal_date,
                    exchange=exchange
                ).first()

                if calendar:
                    # 更新
                    calendar.is_open = int(row['is_open'])
                    calendar.pretrade_date = pretrade_date
                else:
                    # 新增
                    calendar = TradeCalendar(
                        date=cal_date,
                        exchange=exchange,
                        is_open=int(row['is_open']),
                        pretrade_date=pretrade_date
                    )
                    db.add(calendar)
                    synced_count += 1

            except Exception as e:
                continue

        db.commit()

        return {
            "code": 0,
            "message": "success",
            "data": {
                "success": True,
                "synced_count": synced_count,
                "year_range": f"{sync_request.start_year}-{sync_request.end_year}",
                "total_count": len(df),
                "error": None
            }
        }

    except Exception as e:
        db.rollback()
        error_msg = str(e)

        # 判断是否是频率限制
        if "频率" in error_msg or "受限" in error_msg:
            return {
                "code": 1,
                "message": "触发Tushare频率限制",
                "data": {
                    "success": False,
                    "synced_count": 0,
                    "year_range": f"{sync_request.start_year}-{sync_request.end_year}",
                    "error": "trade_cal接口限制为1次/小时，请稍后重试"
                }
            }

        return {
            "code": 1,
            "message": f"同步失败: {error_msg}",
            "data": {
                "success": False,
                "synced_count": 0,
                "year_range": f"{sync_request.start_year}-{sync_request.end_year}",
                "error": error_msg
            }
        }


@router.get("/check/{check_date}", response_model=dict)
async def check_trade_date(
    check_date: date,
    exchange: str = "SSE",
    db: Session = Depends(get_db)
):
    """
    检查某个日期是否为交易日

    :param check_date: 检查的日期
    :param exchange: 交易所
    """
    calendar = db.query(TradeCalendar).filter_by(
        date=check_date,
        exchange=exchange
    ).first()

    if not calendar:
        return {
            "code": 0,
            "message": "该日期未在交易日历中",
            "data": {
                "date": check_date.isoformat(),
                "is_trade_day": None,
                "status": "unknown"
            }
        }

    return {
        "code": 0,
        "message": "success",
        "data": {
            "date": check_date.isoformat(),
            "is_trade_day": calendar.is_open == 1,
            "status": "trade" if calendar.is_open == 1 else "holiday"
        }
    }