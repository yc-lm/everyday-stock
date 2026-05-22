"""系统模块数据库模型"""
from sqlalchemy import Column, String, Integer, Date, DateTime, Text
from sqlalchemy.sql import func

from app.database import Base


class BackfillTask(Base):
    """历史数据回补任务"""

    __tablename__ = "system_backfill_task"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(String(36), unique=True, nullable=False, comment="任务UUID")
    start_date = Column(Date, nullable=False, comment="开始日期")
    end_date = Column(Date, nullable=False, comment="结束日期")
    status = Column(String(20), nullable=False, default="pending", comment="任务状态")
    progress = Column(Integer, default=0, comment="进度百分比")
    total_days = Column(Integer, comment="总交易日数")
    completed_days = Column(Integer, default=0, comment="已完成天数")
    total_records = Column(Integer, default=0, comment="总记录数")
    error_message = Column(Text, comment="错误信息")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    started_at = Column(DateTime, comment="开始时间")
    completed_at = Column(DateTime, comment="完成时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")

    def __repr__(self):
        return f"<BackfillTask(task_id={self.task_id}, status={self.status})>"