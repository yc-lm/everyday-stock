"""技术指标数据Schema"""
from pydantic import BaseModel
from datetime import date
from typing import Optional, List


class IndicatorItem(BaseModel):
    """单日指标数据"""
    date: date
    ma5: Optional[float] = None
    ma10: Optional[float] = None
    ma20: Optional[float] = None
    ma60: Optional[float] = None
    macd: Optional[float] = None
    macds: Optional[float] = None
    macdh: Optional[float] = None
    kdjk: Optional[float] = None
    kdjd: Optional[float] = None
    kdjj: Optional[float] = None
    rsi_6: Optional[float] = None
    rsi_12: Optional[float] = None
    rsi: Optional[float] = None
    rsi_24: Optional[float] = None
    boll_ub: Optional[float] = None
    boll: Optional[float] = None
    boll_lb: Optional[float] = None
    wr_6: Optional[float] = None
    wr_10: Optional[float] = None
    cci: Optional[float] = None
    atr: Optional[float] = None
    obv: Optional[float] = None
    vol_5: Optional[float] = None
    vol_10: Optional[float] = None

    class Config:
        from_attributes = True


class StockIndicatorsData(BaseModel):
    """股票技术指标数据响应"""
    basic: dict
    indicators: List[IndicatorItem]

    class Config:
        from_attributes = True
