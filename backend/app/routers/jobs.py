"""任务日志相关 API 路由"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database import get_db
from app.models import JobLog
from app.schemas import ApiResponse, JobLogListData, JobLogItem

router = APIRouter(prefix="/jobs", tags=["系统管理"])


@router.get("/logs/", response_model=ApiResponse)
async def get_job_logs(
    job_name: Optional[str] = Query(None, description="任务名称筛选"),
    status: Optional[str] = Query(None, description="状态筛选（running/success/failed）"),
    start_date: Optional[str] = Query(None, description="开始日期筛选（YYYY-MM-DD）"),
    end_date: Optional[str] = Query(None, description="结束日期筛选（YYYY-MM-DD）"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: Session = Depends(get_db),
):
    """
    查询任务执行日志

    支持按任务名称、状态、时间范围筛选
    支持分页查询
    """
    # 构建查询
    query = db.query(JobLog)

    # 任务名称筛选
    if job_name:
        query = query.filter(JobLog.job_name.contains(job_name))

    # 状态筛选
    if status:
        query = query.filter(JobLog.status == status)

    # 日期范围筛选
    if start_date:
        from datetime import datetime
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        query = query.filter(JobLog.start_time >= start_dt)

    if end_date:
        from datetime import datetime, timedelta
        end_dt = datetime.strptime(end_date, "%Y-%m-%d") + timedelta(days=1)
        query = query.filter(JobLog.start_time < end_dt)

    # 统计总数
    total = query.count()

    # 排序和分页
    logs = (
        query
        .order_by(desc(JobLog.start_time))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    # 构建响应数据
    data = JobLogListData(
        total=total,
        page=page,
        page_size=page_size,
        logs=[JobLogItem.from_orm(log) for log in logs],
    )

    return ApiResponse(code=0, message="success", data=data)