"""Pydantic 响应模型"""
from typing import Optional, List, Any, Dict
from datetime import date
from pydantic import BaseModel


# ========== 通用响应格式 ==========

class ApiResponse(BaseModel):
    """通用 API 响应格式"""
    code: int = 0
    message: str = "success"
    data: Optional[Any] = None


# ========== 股票基础信息 ==========

class StockBasicModel(BaseModel):
    """股票基础信息模型"""
    code: str
    ts_code: Optional[str] = None
    name: str
    fullname: Optional[str] = None
    area: Optional[str] = None
    industry: Optional[str] = None
    market: Optional[str] = None
    exchange: Optional[str] = None
    list_status: Optional[str] = None
    list_date: Optional[date] = None
    delist_date: Optional[date] = None
    is_hs: Optional[str] = None

    class Config:
        from_attributes = True


# ========== 股票日线数据 ==========

class StockSpotModel(BaseModel):
    """股票日线数据模型"""
    date: date
    code: str
    name: Optional[str] = None  # 通过关联获取
    close: Optional[float] = None  # 收盘价（字段别名）
    changeRate: Optional[float] = None  # 涨跌幅（字段别名）
    changeAmount: Optional[float] = None  # 涨跌额（字段别名）
    volume: Optional[int] = None
    turnover: Optional[int] = None  # 成交额（字段别名）
    amplitude: Optional[float] = None
    turnoverrate: Optional[float] = None
    open: Optional[float] = None  # 开盘价（字段别名）
    high: Optional[float] = None  # 最高价（字段别名）
    low: Optional[float] = None  # 最低价（字段别名）
    preClose: Optional[float] = None  # 昨收价（字段别名）

    class Config:
        from_attributes = True


# ========== 股票列表响应 ==========

class StockListData(BaseModel):
    """股票列表数据"""
    total: int
    page: int
    page_size: int
    list: List[StockSpotModel]


# ========== 首页统计响应 ==========

class DashboardData(BaseModel):
    """首页统计数据"""
    date: str
    total: int
    up_count: int
    down_count: int
    flat_count: int
    total_amount: int
    top_gainers: List[StockSpotModel]
    top_losers: List[StockSpotModel]


# ========== K线数据项 ==========

class KlineItem(BaseModel):
    """K线数据项（含均线）"""
    date: date
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    close: Optional[float] = None
    volume: Optional[int] = None
    change_rate: Optional[float] = None
    change_amount: Optional[float] = None
    ma5: Optional[float] = None
    ma10: Optional[float] = None
    ma20: Optional[float] = None
    ma50: Optional[float] = None
    ma200: Optional[float] = None


# ========== 股票详情响应 ==========

class StockStats(BaseModel):
    """股票统计指标"""
    avg_volume: int
    avg_turnoverrate: float
    max_change_rate: float
    min_change_rate: float
    total_change_rate: float


class StockDetailData(BaseModel):
    """股票详情数据"""
    basic: StockBasicModel
    today: Optional[StockSpotModel] = None
    kline: List[KlineItem]
    stats: StockStats