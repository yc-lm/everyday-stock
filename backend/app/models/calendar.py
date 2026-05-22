"""交易日历数据库模型"""
from sqlalchemy import Column, String, Integer, Date, DateTime, Index
from sqlalchemy.sql import func

from app.database import Base


class TradeCalendar(Base):
    """交易日历"""

    __tablename__ = "trade_calendar"
    __table_args__ = (
        Index("idx_date_exchange", "date", "exchange"),
    )

    date = Column(Date, primary_key=True, comment="日期")
    exchange = Column(String(10), nullable=False, default="SSE", comment="交易所(SSE/SZSE)")
    is_open = Column(Integer, nullable=False, default=1, comment="是否交易(0休市/1交易)")
    pretrade_date = Column(Date, comment="上一个交易日")
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")

    def __repr__(self):
        return f"<TradeCalendar(date={self.date}, is_open={self.is_open})>"