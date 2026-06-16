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
    ma50 = Column(Float, comment='50日均线')
    ma200 = Column(Float, comment='200日均线')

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
    wr_14 = Column(Float, comment='14日威廉指标')
    cci = Column(Float, comment='顺势指标')
    cci_84 = Column(Float, comment='CCI(84)')
    atr = Column(Float, comment='均幅指标')
    obv = Column(Float, comment='能量潮指标')

    # 成交量均线
    vol_5 = Column(Float, comment='5日成交量均线')
    vol_10 = Column(Float, comment='10日成交量均线')

    # DMI 动向指标
    pdi = Column(Float, comment='+DI')
    mdi = Column(Float, comment='-DI')
    dx = Column(Float, comment='DX')
    adx = Column(Float, comment='ADX')
    adxr = Column(Float, comment='ADXR')

    # CR 价格动量指标
    cr = Column(Float, comment='CR')
    cr_ma1 = Column(Float, comment='CR-MA1(5)')
    cr_ma2 = Column(Float, comment='CR-MA2(10)')
    cr_ma3 = Column(Float, comment='CR-MA3(20)')

    # VR 成交量比率
    vr = Column(Float, comment='VR')
    vr_ma = Column(Float, comment='VR均线(6)')

    # ROC 变动率
    roc = Column(Float, comment='ROC(12)')
    roc_ma = Column(Float, comment='ROC均线(6)')
    roc_ema = Column(Float, comment='ROC的EMA(9)')

    # DMA 平行线差
    dma = Column(Float, comment='DMA')
    dma_ma = Column(Float, comment='DMA均线(10)')

    # TRIX
    trix = Column(Float, comment='TRIX(12)')
    trix_ma = Column(Float, comment='TRIX均线(20)')

    # TEMA
    tema = Column(Float, comment='三重指数移动平均(14)')

    # SAR
    sar = Column(Float, comment='抛物线指标')

    # PSY 心理线
    psy = Column(Float, comment='PSY(12)')
    psy_ma = Column(Float, comment='PSY均线(6)')

    # BRAR 人气意愿指标
    br = Column(Float, comment='BR')
    ar = Column(Float, comment='AR')

    # EMV 简易波动指标
    emv = Column(Float, comment='EMV(14)')
    emv_ma = Column(Float, comment='EMV均线(9)')

    # BIAS 乖离率
    bias_6 = Column(Float, comment='BIAS(6)')
    bias_12 = Column(Float, comment='BIAS(12)')
    bias_24 = Column(Float, comment='BIAS(24)')

    # MFI 资金流量指标
    mfi = Column(Float, comment='MFI(14)')
    mfi_ma = Column(Float, comment='MFI均线(6)')

    # VWMA 成交量加权平均
    vwma = Column(Float, comment='VWMA(14)')
    mvwma = Column(Float, comment='MVWMA(6)')

    # PPO 价格震荡百分比
    ppo = Column(Float, comment='PPO')
    ppo_signal = Column(Float, comment='PPO信号线')
    ppo_hist = Column(Float, comment='PPO柱状')

    # WT 波段趋势
    wt1 = Column(Float, comment='WT1')
    wt2 = Column(Float, comment='WT2')

    # Supertrend 超级趋势
    supertrend_ub = Column(Float, comment='Supertrend上轨')
    supertrend = Column(Float, comment='Supertrend')
    supertrend_lb = Column(Float, comment='Supertrend下轨')

    # DPO 区间震荡线
    dpo = Column(Float, comment='DPO')
    dpo_ma = Column(Float, comment='DPO均线(6)')

    # VHF 十字过滤线
    vhf = Column(Float, comment='VHF(28)')

    # RVI 相对离散指数
    rvi = Column(Float, comment='RVI')
    rvi_signal = Column(Float, comment='RVI信号线')

    # FI 劲道指数
    fi = Column(Float, comment='FI')
    force_2 = Column(Float, comment='FI-EMA(2)')
    force_13 = Column(Float, comment='FI-EMA(13)')

    # ENE 轨道线
    ene_ue = Column(Float, comment='ENE上轨')
    ene = Column(Float, comment='ENE中轨')
    ene_le = Column(Float, comment='ENE下轨')

    # STOCHRSI 随机RSI
    stochrsi_k = Column(Float, comment='StochRSI-K')
    stochrsi_d = Column(Float, comment='StochRSI-D')

    __table_args__ = (
        Index('idx_indicator_code_date', 'code', 'date'),
    )
