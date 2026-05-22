"""任务日志Schema"""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class JobLogItem(BaseModel):
    """任务日志项"""
    id: int
    job_name: str
    job_type: Optional[str] = None
    start_time: datetime
    end_time: Optional[datetime] = None
    duration: Optional[float] = None
    status: str
    success_count: int
    error_count: int
    error_message: Optional[str] = None
    
    class Config:
        from_attributes = True


class JobLogListData(BaseModel):
    """任务日志列表响应"""
    total: int
    page: int
    page_size: int
    logs: List[JobLogItem]

    class Config:
        from_attributes = True