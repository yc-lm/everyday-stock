"""股票技术指标数据模型"""
from sqlalchemy import Column, String, Float, Date, Index
from app.database import Base


class StockIndicator(Base):
    """股票技术指标数据表"""
    __tablename__ = 'cn_stock_indicators'

    date = Column(Date, nullable=False, primary_key=True, comment='交易日期')
    code = Column(String(6), nullable=False, primary_key=True, comment='股票代码')

    # 均线指标
    ma5 = Column(Float, comment='5日均线')
    ma10 = Column(Float, comment='10日均线')
    ma20 = Column(Float, comment='20日均线')
    ma60 = Column(Float, comment='60日均线')

    # MACD指标
    macd = Column(Float, comment='DIF线')
    macds = Column(Float, comment='DEA线')
    macdh = Column(Float, comment='MACD柱')

    # KDJ指标
    kdjk = Column(Float, comment='K值')
    kdjd = Column(Float, comment='D值')
    kdjj = Column(Float, comment='J值')

    # RSI指标
    rsi_6 = Column(Float, comment='6日RSI')
    rsi_12 = Column(Float, comment='12日RSI')
    rsi = Column(Float, comment='14日RSI')
    rsi_24 = Column(Float, comment='24日RSI')

    # BOLL指标
    boll_ub = Column(Float, comment='布林上轨')
    boll = Column(Float, comment='布林中轨')
    boll_lb = Column(Float, comment='布林下轨')

    # 其他指标
    wr_6 = Column(Float, comment='6日威廉指标')
    wr_10 = Column(Float, comment='10日威廉指标')
    cci = Column(Float, comment='顺势指标')
    atr = Column(Float, comment='均幅指标')
    obv = Column(Float, comment='能量潮指标')

    # 成交量均线
    vol_5 = Column(Float, comment='5日成交量均线')
    vol_10 = Column(Float, comment='10日成交量均线')

    __table_args__ = (
        Index('idx_code_date', 'code', 'date'),
    )
