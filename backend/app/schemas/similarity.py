"""相似K线响应 Schema。"""
from datetime import date as date_type
from typing import List, Optional, Dict, Any

from pydantic import BaseModel


class MatchKline(BaseModel):
    """匹配实例的 K 线点（形态段 + 真实后续5日）。"""
    date: Optional[date_type] = None
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    close: Optional[float] = None
    volume: Optional[int] = None


class SimilarMatch(BaseModel):
    """单个相似匹配实例。"""
    code: str
    name: str
    end_date: Optional[date_type] = None
    similarity: float            # 0~1
    kline: List[MatchKline]      # 形态段 N 天 + 真实后续 5 日
    return_5d: float             # 该匹配真实后续 5 日收益 %


class ForecastStat(BaseModel):
    """聚合预测统计。"""
    avg_return: float
    win_rate: float
    sample_count: int
    distribution: Dict[str, float]   # {min,p25,median,p75,max}


class QueryInfo(BaseModel):
    """当前股票查询段信息。"""
    code: str
    name: str
    end_date: Optional[date_type] = None
    window: int
    latest_close: Optional[float] = None
    kline: List[MatchKline] = []     # 当前股最近 N 天真实 K 线


class SimilarityResult(BaseModel):
    """相似K线完整响应。"""
    query: QueryInfo
    forecast_path: List[float]       # 预测后续 1~5 日平均相对收益路径（画虚线）
    forecast: ForecastStat
    sample_count: int
    matches: List[SimilarMatch]      # top_k 个匹配（已按相似度降序）
