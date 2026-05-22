"""股票每日基本面数据模型"""
from sqlalchemy import Column, String, Float, BigInteger, Date, Index
from app.database import Base


class StockDailyBasic(Base):
    """股票每日基本面数据表"""
    __tablename__ = 'cn_stock_daily_basic'

    trade_date = Column(Date, nullable=False, primary_key=True, comment='交易日期')
    ts_code = Column(String(10), nullable=False, primary_key=True, comment='TS股票代码')
    code = Column(String(6), index=True, comment='股票代码')

    # 价格数据
    close = Column(Float, comment='当日收盘价')

    # 换手率相关
    turnover_rate = Column(Float, comment='换手率（%）')
    turnover_rate_f = Column(Float, comment='换手率（自由流通股）')
    volume_ratio = Column(Float, comment='量比')

    # 估值指标
    pe = Column(Float, comment='市盈率')
    pe_ttm = Column(Float, comment='市盈率TTM')
    pb = Column(Float, comment='市净率')
    ps = Column(Float, comment='市销率')
    ps_ttm = Column(Float, comment='市销率TTM')
    dv_ratio = Column(Float, comment='股息率（%）')
    dv_ttm = Column(Float, comment='股息率TTM（%）')

    # 股本结构
    total_share = Column(BigInteger, comment='总股本（万股）')
    float_share = Column(BigInteger, comment='流通股本（万股）')
    free_share = Column(BigInteger, comment='自由流通股本（万股）')

    # 市值数据
    total_mv = Column(BigInteger, comment='总市值（万元）')
    circ_mv = Column(BigInteger, comment='流通市值（万元）')

    __table_args__ = (
        Index('idx_code', 'code'),
        Index('idx_trade_date', 'trade_date'),
    )
