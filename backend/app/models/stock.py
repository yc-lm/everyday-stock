"""数据库模型"""
from sqlalchemy import Column, String, Integer, Float, Date, BigInteger, Index, PrimaryKeyConstraint
from sqlalchemy.orm import relationship

from app.database import Base


class StockBasic(Base):
    """股票基础信息模型"""

    __tablename__ = "cn_stock_basic"

    code = Column(String(6), primary_key=True, comment="股票代码")
    ts_code = Column(String(10), comment="TS代码")
    name = Column(String(20), nullable=False, comment="股票名称")
    fullname = Column(String(50), comment="全称")
    area = Column(String(10), comment="地域")
    industry = Column(String(20), comment="行业")
    market = Column(String(10), comment="市场类型")
    exchange = Column(String(10), comment="交易所")
    list_status = Column(String(1), comment="上市状态")
    list_date = Column(Date, comment="上市日期")
    delist_date = Column(Date, comment="退市日期")
    is_hs = Column(String(1), comment="沪深港通")

    def __repr__(self):
        return f"<StockBasic(code={self.code}, name={self.name})>"


class StockSpot(Base):
    """股票日线数据模型"""

    __tablename__ = "cn_stock_spot"

    # 复合主键
    __table_args__ = (
        PrimaryKeyConstraint("date", "code"),
        Index("idx_code_date", "code", "date"),
    )

    date = Column(Date, nullable=False, comment="交易日期")
    code = Column(String(6), nullable=False, comment="股票代码")
    new_price = Column(Float, comment="收盘价")
    change_rate = Column(Float, comment="涨跌幅")
    ups_downs = Column(Float, comment="涨跌额")
    volume = Column(BigInteger, comment="成交量")
    deal_amount = Column(BigInteger, comment="成交额")
    amplitude = Column(Float, comment="振幅")
    turnoverrate = Column(Float, comment="换手率")
    open_price = Column(Float, comment="开盘价")
    high_price = Column(Float, comment="最高价")
    low_price = Column(Float, comment="最低价")
    pre_close_price = Column(Float, comment="昨收价")

    def __repr__(self):
        return f"<StockSpot(code={self.code}, date={self.date})>"