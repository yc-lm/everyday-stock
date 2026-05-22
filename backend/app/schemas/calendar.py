"""交易日历相关 Schema"""
from datetime import date
from typing import List
from pydantic import BaseModel


class CalendarSyncRequest(BaseModel):
    """同步交易日历请求"""
    start_year: int  # 开始年份
    end_year: int    # 结束年份


class CalendarQuery(BaseModel):
    """查询交易日历请求"""
    year: int        # 年份
    exchange: str = "SSE"  # 交易所


class TradeCalendarResponse(BaseModel):
    """交易日历响应"""
    date: date
    exchange: str
    is_open: int
    pretrade_date: date | None = None

    class Config:
        from_attributes = True


class CalendarStats(BaseModel):
    """交易日历统计"""
    year: int
    total_days: int      # 总天数
    trade_days: int      # 交易日数
    holiday_days: int    # 休市天数
    exchange: str


class CalendarSyncResponse(BaseModel):
    """同步响应"""
    success: bool
    message: str
    synced_count: int    # 同步的数据条数
    year_range: str      # 年份范围
    error: str | None = None