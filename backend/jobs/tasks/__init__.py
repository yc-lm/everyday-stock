"""任务模块"""
from .base_task import BaseTask
from .fetch_daily_basic import FetchDailyBasicTask
from .fetch_realtime import FetchRealtimeTask

__all__ = [
    "BaseTask",
    "FetchDailyBasicTask",
    "FetchRealtimeTask",
]