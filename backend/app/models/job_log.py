"""任务执行日志模型"""
from sqlalchemy import Column, String, Integer, Float, DateTime, Text
from app.database import Base


class JobLog(Base):
    """定时任务执行日志表"""
    __tablename__ = 'cn_job_logs'

    id = Column(Integer, autoincrement=True, primary_key=True, comment='日志ID')
    job_name = Column(String(50), nullable=False, index=True, comment='任务名称')
    job_type = Column(String(20), comment='任务类型')
    start_time = Column(DateTime, nullable=False, index=True, comment='开始时间')
    end_time = Column(DateTime, comment='结束时间')
    duration = Column(Float, comment='执行时长（秒）')
    status = Column(String(20), nullable=False, index=True, comment='执行状态')
    success_count = Column(Integer, default=0, comment='成功记录数')
    error_count = Column(Integer, default=0, comment='失败记录数')
    error_message = Column(Text, comment='错误信息')
    log_detail = Column(Text, comment='详细日志')