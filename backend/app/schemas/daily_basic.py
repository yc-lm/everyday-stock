"""基本面数据Schema"""
from pydantic import BaseModel
from datetime import date
from typing import Optional, List


class DailyBasicItem(BaseModel):
    """单日基本面数据"""
    trade_date: Optional[date] = None
    close: Optional[float] = None
    turnover_rate: Optional[float] = None
    turnover_rate_f: Optional[float] = None
    volume_ratio: Optional[float] = None
    pe: Optional[float] = None
    pe_ttm: Optional[float] = None
    pb: Optional[float] = None
    ps: Optional[float] = None
    ps_ttm: Optional[float] = None
    dv_ratio: Optional[float] = None
    dv_ttm: Optional[float] = None
    total_share: Optional[int] = None
    float_share: Optional[int] = None
    free_share: Optional[int] = None
    total_mv: Optional[int] = None
    circ_mv: Optional[int] = None

    class Config:
        from_attributes = True


class LatestBasic(BaseModel):
    """最新基本面数据"""
    turnover_rate: Optional[float] = None
    pe: Optional[float] = None
    pb: Optional[float] = None
    total_mv: Optional[int] = None

    class Config:
        from_attributes = True


class StockBasicData(BaseModel):
    """股票基本面数据响应"""
    basic: dict
    daily_basic: List[DailyBasicItem]
    latest: LatestBasic

    class Config:
        from_attributes = True
