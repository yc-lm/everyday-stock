"""Schema 模块"""
# Use relative imports to avoid circular import issues
from .stock import (
    ApiResponse,
    StockBasicModel,
    StockSpotModel,
    StockListData,
    DashboardData,
    StockDetailData,
    StockStats,
    KlineItem,
)
from .system import (
    BackfillTaskCreate,
    BackfillTaskResponse,
    BackfillTaskListResponse,
)
from .calendar import (
    CalendarSyncRequest,
    CalendarQuery,
    TradeCalendarResponse,
    CalendarStats,
    CalendarSyncResponse,
)
from .daily_basic import (
    DailyBasicItem,
    LatestBasic,
    StockBasicData,
)
from .indicator import (
    IndicatorItem,
    StockIndicatorsData,
)
from .similarity import (
    MatchKline,
    SimilarMatch,
    ForecastStat,
    QueryInfo,
    SimilarityResult,
)
from .job_log import (
    JobLogItem,
    JobLogListData,
)

__all__ = [
    "ApiResponse",
    "StockBasicModel",
    "StockSpotModel",
    "StockListData",
    "DashboardData",
    "StockDetailData",
    "StockStats",
    "KlineItem",
    "BackfillTaskCreate",
    "BackfillTaskResponse",
    "BackfillTaskListResponse",
    "CalendarSyncRequest",
    "CalendarQuery",
    "TradeCalendarResponse",
    "CalendarStats",
    "CalendarSyncResponse",
    "DailyBasicItem",
    "LatestBasic",
    "StockBasicData",
    "IndicatorItem",
    "StockIndicatorsData",
    "MatchKline",
    "SimilarMatch",
    "ForecastStat",
    "QueryInfo",
    "SimilarityResult",
    "JobLogItem",
    "JobLogListData",
]