"""技术指标数据Schema"""
from pydantic import BaseModel
from datetime import date
from typing import Optional, List


class IndicatorItem(BaseModel):
    """单日指标数据"""
    date: date

    # MA
    ma5: Optional[float] = None
    ma10: Optional[float] = None
    ma20: Optional[float] = None
    ma50: Optional[float] = None
    ma60: Optional[float] = None
    ma200: Optional[float] = None

    # MACD
    macd: Optional[float] = None
    macds: Optional[float] = None
    macdh: Optional[float] = None

    # KDJ
    kdjk: Optional[float] = None
    kdjd: Optional[float] = None
    kdjj: Optional[float] = None

    # RSI
    rsi_6: Optional[float] = None
    rsi_12: Optional[float] = None
    rsi: Optional[float] = None
    rsi_24: Optional[float] = None

    # BOLL
    boll_ub: Optional[float] = None
    boll: Optional[float] = None
    boll_lb: Optional[float] = None

    # WR
    wr_6: Optional[float] = None
    wr_10: Optional[float] = None
    wr_14: Optional[float] = None

    # CCI
    cci: Optional[float] = None
    cci_84: Optional[float] = None

    # ATR
    atr: Optional[float] = None

    # OBV
    obv: Optional[float] = None

    # VOL MA
    vol_5: Optional[float] = None
    vol_10: Optional[float] = None

    # DMI
    pdi: Optional[float] = None
    mdi: Optional[float] = None
    dx: Optional[float] = None
    adx: Optional[float] = None
    adxr: Optional[float] = None

    # CR
    cr: Optional[float] = None
    cr_ma1: Optional[float] = None
    cr_ma2: Optional[float] = None
    cr_ma3: Optional[float] = None

    # VR
    vr: Optional[float] = None
    vr_ma: Optional[float] = None

    # ROC
    roc: Optional[float] = None
    roc_ma: Optional[float] = None
    roc_ema: Optional[float] = None

    # DMA
    dma: Optional[float] = None
    dma_ma: Optional[float] = None

    # TRIX
    trix: Optional[float] = None
    trix_ma: Optional[float] = None

    # TEMA
    tema: Optional[float] = None

    # SAR
    sar: Optional[float] = None

    # PSY
    psy: Optional[float] = None
    psy_ma: Optional[float] = None

    # BRAR
    br: Optional[float] = None
    ar: Optional[float] = None

    # EMV
    emv: Optional[float] = None
    emv_ma: Optional[float] = None

    # BIAS
    bias_6: Optional[float] = None
    bias_12: Optional[float] = None
    bias_24: Optional[float] = None

    # MFI
    mfi: Optional[float] = None
    mfi_ma: Optional[float] = None

    # VWMA
    vwma: Optional[float] = None
    mvwma: Optional[float] = None

    # PPO
    ppo: Optional[float] = None
    ppo_signal: Optional[float] = None
    ppo_hist: Optional[float] = None

    # WT (Williams %R / Awesome Oscillator variant)
    wt1: Optional[float] = None
    wt2: Optional[float] = None

    # Supertrend
    supertrend_ub: Optional[float] = None
    supertrend: Optional[float] = None
    supertrend_lb: Optional[float] = None

    # DPO
    dpo: Optional[float] = None
    dpo_ma: Optional[float] = None

    # VHF
    vhf: Optional[float] = None

    # RVI
    rvi: Optional[float] = None
    rvi_signal: Optional[float] = None

    # Force Index
    fi: Optional[float] = None
    force_2: Optional[float] = None
    force_13: Optional[float] = None

    # ENE
    ene_ue: Optional[float] = None
    ene: Optional[float] = None
    ene_le: Optional[float] = None

    # StochRSI
    stochrsi_k: Optional[float] = None
    stochrsi_d: Optional[float] = None

    class Config:
        from_attributes = True


class StockIndicatorsData(BaseModel):
    """股票技术指标数据响应"""
    code: str
    name: str
    kline: List[dict]
    indicators: List[IndicatorItem]

    class Config:
        from_attributes = True
