"""系统模块 Pydantic Schema"""
from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel


# ========== 回补任务 ==========

class BackfillTaskCreate(BaseModel):
    """创建回补任务请求"""
    start_date: date
    end_date: date


class BackfillTaskResponse(BaseModel):
    """回补任务响应"""
    task_id: str
    start_date: date
    end_date: date
    status: str
    progress: int
    total_days: Optional[int] = None
    completed_days: int = 0
    total_records: int = 0
    error_message: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class BackfillTaskListResponse(BaseModel):
    """任务列表响应"""
    total: int
    list: list[BackfillTaskResponse]