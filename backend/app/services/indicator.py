"""技术指标计算服务"""
import logging
from datetime import date, timedelta
from typing import List, Dict, Any
import numpy as np
import pandas as pd
import talib
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.stock import StockSpot
from app.models.indicator import StockIndicator

logger = logging.getLogger(__name__)


class IndicatorService:
    """技术指标计算服务"""

    def calculate_indicators(self, db: Session, trade_date: date) -> int:
        """
        计算指定日期所有股票的技术指标

        :param db: 数据库会话
        :param trade_date: 交易日期
        :return: 成功计算的股票数量
        """
        logger.info(f"开始计算 {trade_date} 的技术指标")

        # 获取当日所有股票代码
        stocks = db.query(StockSpot.code).filter(
            StockSpot.date == trade_date
        ).distinct().all()

        if not stocks:
            logger.warning(f"{trade_date} 没有找到股票数据")
            return 0

        logger.info(f"找到 {len(stocks)} 只股票需要计算")

        success_count = 0
        for (code,) in stocks:
            try:
                # 获取历史数据（至少60天用于计算ma60）
                start_date = trade_date - timedelta(days=250)  # 获取250天数据确保有足够数据
                history_data = db.query(StockSpot).filter(
                    and_(
                        StockSpot.code == code,
                        StockSpot.date <= trade_date,
                        StockSpot.date >= start_date
                    )
                ).order_by(StockSpot.date.asc()).all()

                # 至少需要60条数据才能计算所有指标
                if len(history_data) < 10:
                    logger.warning(f"股票 {code} 历史数据不足，跳过")
                    continue

                # 转换为DataFrame
                df_data = []
                for item in history_data:
                    df_data.append({
                        'date': item.date,
                        'open': item.open_price,
                        'high': item.high_price,
                        'low': item.low_price,
                        'close': item.new_price,
                        'volume': item.volume,
                        'amount': item.deal_amount
                    })

                df = pd.DataFrame(df_data)

                # 计算指标
                indicators = self._calculate_all_indicators(df)

                if indicators:
                    # 保存到数据库
                    self._save_indicator(db, trade_date, code, indicators)
                    success_count += 1

            except Exception as e:
                logger.error(f"计算股票 {code} 指标失败: {e}")
                continue

        db.commit()
        logger.info(f"成功计算 {success_count} 只股票的技术指标")
        return success_count

    def _calculate_all_indicators(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        计算所有技术指标（对齐 my-stock 的 32 种指标 ~75 字段）

        :param df: 包含历史数据的DataFrame (columns: date, open, high, low, close, volume, amount)
        :return: 指标字典（每项为最后一天的值或 None）
        """
        try:
            close = df['close'].values.astype(np.float64)
            high = df['high'].values.astype(np.float64)
            low = df['low'].values.astype(np.float64)
            open_price = df['open'].values.astype(np.float64)
            volume = df['volume'].values.astype(np.float64)
            amount = df['amount'].values.astype(np.float64)

            indicators = {}

            with np.errstate(divide='ignore', invalid='ignore'):

                # ===== 1. 均线指标 MA =====
                indicators['ma5'] = self._safe_value(talib.MA(close, timeperiod=5))
                indicators['ma10'] = self._safe_value(talib.MA(close, timeperiod=10))
                indicators['ma20'] = self._safe_value(talib.MA(close, timeperiod=20))
                indicators['ma50'] = self._safe_value(talib.MA(close, timeperiod=50))
                indicators['ma60'] = self._safe_value(talib.MA(close, timeperiod=60))
                indicators['ma200'] = self._safe_value(talib.MA(close, timeperiod=200))

                # ===== 2. MACD =====
                macd, macds, macdh = talib.MACD(close, fastperiod=12, slowperiod=26, signalperiod=9)
                indicators['macd'] = self._safe_value(macd)
                indicators['macds'] = self._safe_value(macds)
                indicators['macdh'] = self._safe_value(macdh)

                # ===== 3. KDJ（slowk_matype=1, slowd_matype=1 对齐通达信）=====
                slowk, slowd = talib.STOCH(high, low, close,
                                           fastk_period=9, slowk_period=5,
                                           slowk_matype=1, slowd_period=5, slowd_matype=1)
                kdjj = 3 * slowk - 2 * slowd
                indicators['kdjk'] = self._safe_value(slowk)
                indicators['kdjd'] = self._safe_value(slowd)
                indicators['kdjj'] = self._safe_value(kdjj)

                # ===== 4. RSI =====
                indicators['rsi_6'] = self._safe_value(talib.RSI(close, timeperiod=6))
                indicators['rsi_12'] = self._safe_value(talib.RSI(close, timeperiod=12))
                indicators['rsi'] = self._safe_value(talib.RSI(close, timeperiod=14))
                indicators['rsi_24'] = self._safe_value(talib.RSI(close, timeperiod=24))

                # ===== 5. BOLL =====
                upper, middle, lower = talib.BBANDS(close, timeperiod=20, nbdevup=2, nbdevdn=2, matype=0)
                indicators['boll_ub'] = self._safe_value(upper)
                indicators['boll'] = self._safe_value(middle)
                indicators['boll_lb'] = self._safe_value(lower)

                # ===== 6. WR =====
                indicators['wr_6'] = self._safe_value(talib.WILLR(high, low, close, timeperiod=6))
                indicators['wr_10'] = self._safe_value(talib.WILLR(high, low, close, timeperiod=10))
                indicators['wr_14'] = self._safe_value(talib.WILLR(high, low, close, timeperiod=14))

                # ===== 7. CCI =====
                indicators['cci'] = self._safe_value(talib.CCI(high, low, close, timeperiod=14))
                indicators['cci_84'] = self._safe_value(talib.CCI(high, low, close, timeperiod=84))

                # ===== 8. ATR =====
                atr_arr = talib.ATR(high, low, close, timeperiod=14)
                indicators['atr'] = self._safe_value(atr_arr)

                # ===== 9. OBV =====
                indicators['obv'] = self._safe_value(talib.OBV(close, volume))

                # ===== 10. VOL MA =====
                indicators['vol_5'] = self._safe_value(talib.MA(volume, timeperiod=5))
                indicators['vol_10'] = self._safe_value(talib.MA(volume, timeperiod=10))

                # ===== 11. DMI（自定义实现，对齐通达信） =====
                prev_close = np.zeros_like(close)
                prev_close[1:] = close[:-1]
                h_l = high - low
                h_cy = np.abs(high - prev_close)
                cy_l = np.abs(prev_close - low)
                tr_arr = np.maximum(h_l, np.maximum(h_cy, cy_l))

                high_delta = np.zeros_like(high)
                high_delta[1:] = np.diff(high)
                high_m = (high_delta + np.abs(high_delta)) / 2

                low_delta = np.zeros_like(low)
                low_delta[1:] = -np.diff(low)
                low_m = (low_delta + np.abs(low_delta)) / 2

                pdm = talib.EMA(np.where(high_m > low_m, high_m, 0), timeperiod=14)
                mdm = talib.EMA(np.where(low_m > high_m, low_m, 0), timeperiod=14)
                atr_for_dmi = talib.EMA(tr_arr, timeperiod=14)

                pdi_val = np.where(atr_for_dmi != 0, pdm / atr_for_dmi * 100, 0)
                mdi_val = np.where(atr_for_dmi != 0, mdm / atr_for_dmi * 100, 0)
                dx_val = np.where((pdi_val + mdi_val) != 0,
                                  np.abs(pdi_val - mdi_val) / (pdi_val + mdi_val) * 100, 0)
                adx_val = talib.EMA(dx_val, timeperiod=6)
                adxr_val = talib.EMA(adx_val, timeperiod=6)

                indicators['pdi'] = self._safe_value(pdi_val)
                indicators['mdi'] = self._safe_value(mdi_val)
                indicators['dx'] = self._safe_value(dx_val)
                indicators['adx'] = self._safe_value(adx_val)
                indicators['adxr'] = self._safe_value(adxr_val)

                # ===== 12. CR =====
                m_price = np.where(volume != 0, amount / volume, 0)
                m_price_sf1 = np.zeros_like(m_price)
                m_price_sf1[1:] = m_price[:-1]

                h_m_val = high - np.minimum(m_price_sf1, high)
                m_l_val = m_price_sf1 - np.minimum(m_price_sf1, low)
                h_m_sum = talib.SUM(h_m_val, timeperiod=26)
                m_l_sum = talib.SUM(m_l_val, timeperiod=26)
                cr_val = np.where(m_l_sum != 0, h_m_sum / m_l_sum * 100, 0)
                cr_val = np.where(np.isfinite(cr_val), cr_val, 0)

                indicators['cr'] = self._safe_value(cr_val)
                indicators['cr_ma1'] = self._safe_value(talib.MA(cr_val, timeperiod=5))
                indicators['cr_ma2'] = self._safe_value(talib.MA(cr_val, timeperiod=10))
                indicators['cr_ma3'] = self._safe_value(talib.MA(cr_val, timeperiod=20))

                # ===== 13. VR =====
                p_change = np.zeros_like(close)
                p_change[1:] = close[1:] - close[:-1]
                av = np.where(p_change > 0, volume, 0)
                bv = np.where(p_change < 0, volume, 0)
                cv = np.where(p_change == 0, volume, 0)
                avs = talib.SUM(av, timeperiod=26)
                bvs = talib.SUM(bv, timeperiod=26)
                cvs = talib.SUM(cv, timeperiod=26)
                vr_val = np.where((bvs + cvs / 2) != 0,
                                  (avs + cvs / 2) / (bvs + cvs / 2) * 100, 0)
                vr_val = np.where(np.isfinite(vr_val), vr_val, 0)

                indicators['vr'] = self._safe_value(vr_val)
                indicators['vr_ma'] = self._safe_value(talib.MA(vr_val, timeperiod=6))

                # ===== 14. ROC =====
                roc_arr = talib.ROC(close, timeperiod=12)
                roc_arr = np.where(np.isfinite(roc_arr), roc_arr, 0)
                indicators['roc'] = self._safe_value(roc_arr)
                indicators['roc_ma'] = self._safe_value(talib.MA(roc_arr, timeperiod=6))
                indicators['roc_ema'] = self._safe_value(talib.EMA(roc_arr, timeperiod=9))

                # ===== 15. DMA =====
                ma10_val = talib.MA(close, timeperiod=10)
                ma50_val = talib.MA(close, timeperiod=50)
                dma_val = ma10_val - ma50_val
                indicators['dma'] = self._safe_value(dma_val)
                indicators['dma_ma'] = self._safe_value(talib.MA(dma_val, timeperiod=10))

                # ===== 16. TRIX =====
                trix_arr = talib.TRIX(close, timeperiod=12)
                trix_arr = np.where(np.isfinite(trix_arr), trix_arr, 0)
                indicators['trix'] = self._safe_value(trix_arr)
                indicators['trix_ma'] = self._safe_value(talib.MA(trix_arr, timeperiod=20))

                # ===== 17. TEMA =====
                indicators['tema'] = self._safe_value(talib.TEMA(close, timeperiod=14))

                # ===== 18. SAR =====
                indicators['sar'] = self._safe_value(talib.SAR(high, low))

                # ===== 19. PSY =====
                price_up = np.zeros_like(close)
                price_up[1:] = np.where(close[1:] > close[:-1], 1.0, 0.0)
                price_up_sum = talib.SUM(price_up, timeperiod=12)
                psy_val = np.where(np.isfinite(price_up_sum), price_up_sum / 12.0 * 100, 0)
                indicators['psy'] = self._safe_value(psy_val)
                indicators['psy_ma'] = self._safe_value(talib.MA(psy_val, timeperiod=6))

                # ===== 20. BRAR =====
                h_o = high - open_price
                o_l = open_price - low
                h_o_sum = talib.SUM(h_o, timeperiod=26)
                o_l_sum = talib.SUM(o_l, timeperiod=26)
                ar_val = np.where(o_l_sum != 0, h_o_sum / o_l_sum * 100, 0)
                ar_val = np.where(np.isfinite(ar_val), ar_val, 0)

                h_cy_sum = talib.SUM(h_cy, timeperiod=26)
                cy_l_sum = talib.SUM(cy_l, timeperiod=26)
                br_val = np.where(cy_l_sum != 0, h_cy_sum / cy_l_sum * 100, 0)
                br_val = np.where(np.isfinite(br_val), br_val, 0)

                indicators['br'] = self._safe_value(br_val)
                indicators['ar'] = self._safe_value(ar_val)

                # ===== 21. EMV =====
                hl_avg = (high + low) / 2.0
                prev_high = np.zeros_like(high)
                prev_high[1:] = high[:-1]
                prev_low = np.zeros_like(low)
                prev_low[1:] = low[:-1]
                phl_avg = (prev_high + prev_low) / 2.0
                emv_em = np.where(amount != 0, (hl_avg - phl_avg) * h_l / amount, 0)
                emv_em = np.where(np.isfinite(emv_em), emv_em, 0)
                emv_val = talib.SUM(emv_em, timeperiod=14)
                emv_val = np.where(np.isfinite(emv_val), emv_val, 0)
                indicators['emv'] = self._safe_value(emv_val)
                indicators['emv_ma'] = self._safe_value(talib.MA(emv_val, timeperiod=9))

                # ===== 22. BIAS =====
                ma6_val = talib.MA(close, timeperiod=6)
                ma12_val = talib.MA(close, timeperiod=12)
                ma24_val = talib.MA(close, timeperiod=24)
                bias_6_val = np.where(ma6_val != 0, (close - ma6_val) / ma6_val * 100, 0)
                bias_12_val = np.where(ma12_val != 0, (close - ma12_val) / ma12_val * 100, 0)
                bias_24_val = np.where(ma24_val != 0, (close - ma24_val) / ma24_val * 100, 0)
                bias_6_val = np.where(np.isfinite(bias_6_val), bias_6_val, 0)
                bias_12_val = np.where(np.isfinite(bias_12_val), bias_12_val, 0)
                bias_24_val = np.where(np.isfinite(bias_24_val), bias_24_val, 0)
                indicators['bias_6'] = self._safe_value(bias_6_val)
                indicators['bias_12'] = self._safe_value(bias_12_val)
                indicators['bias_24'] = self._safe_value(bias_24_val)

                # ===== 23. MFI =====
                mfi_arr = talib.MFI(high, low, close, volume, timeperiod=14)
                mfi_arr = np.where(np.isfinite(mfi_arr), mfi_arr, 0)
                indicators['mfi'] = self._safe_value(mfi_arr)
                indicators['mfi_ma'] = self._safe_value(talib.MA(mfi_arr, timeperiod=6))

                # ===== 24. VWMA =====
                tpv_14 = talib.SUM(amount, timeperiod=14)
                vol_14 = talib.SUM(volume, timeperiod=14)
                vwma_val = np.where(vol_14 != 0, tpv_14 / vol_14, 0)
                vwma_val = np.where(np.isfinite(vwma_val), vwma_val, 0)
                indicators['vwma'] = self._safe_value(vwma_val)
                indicators['mvwma'] = self._safe_value(talib.MA(vwma_val, timeperiod=6))

                # ===== 25. PPO =====
                ppo_arr = talib.PPO(close, fastperiod=12, slowperiod=26, matype=1)
                ppo_arr = np.where(np.isfinite(ppo_arr), ppo_arr, 0)
                ppos_arr = talib.EMA(ppo_arr, timeperiod=9)
                ppos_arr = np.where(np.isfinite(ppos_arr), ppos_arr, 0)
                ppoh_arr = ppo_arr - ppos_arr
                indicators['ppo'] = self._safe_value(ppo_arr)
                indicators['ppo_signal'] = self._safe_value(ppos_arr)
                indicators['ppo_hist'] = self._safe_value(ppoh_arr)

                # ===== 26. STOCHRSI（自定义实现，对齐通达信） =====
                rsi_14 = talib.RSI(close, timeperiod=14)
                rsi_14 = np.where(np.isfinite(rsi_14), rsi_14, 0)
                rsi_min = talib.MIN(rsi_14, timeperiod=14)
                rsi_max = talib.MAX(rsi_14, timeperiod=14)
                stochrsi_k = np.where((rsi_max - rsi_min) != 0,
                                      (rsi_14 - rsi_min) / (rsi_max - rsi_min) * 100, 0)
                stochrsi_k = np.where(np.isfinite(stochrsi_k), stochrsi_k, 0)
                stochrsi_d = talib.MA(stochrsi_k, timeperiod=3)
                stochrsi_d = np.where(np.isfinite(stochrsi_d), stochrsi_d, 0)
                indicators['stochrsi_k'] = self._safe_value(stochrsi_k)
                indicators['stochrsi_d'] = self._safe_value(stochrsi_d)

                # ===== 27. WT (Wave Trend) =====
                esa = talib.EMA(m_price, timeperiod=10)
                esa = np.where(np.isfinite(esa), esa, 0)
                esa_d = talib.EMA(np.abs(m_price - esa), timeperiod=10)
                esa_d = np.where(np.isfinite(esa_d), esa_d, 0)
                esa_ci = np.where(esa_d * 0.015 != 0, (m_price - esa) / (0.015 * esa_d), 0)
                esa_ci = np.where(np.isfinite(esa_ci), esa_ci, 0)
                wt1_val = talib.EMA(esa_ci, timeperiod=21)
                wt1_val = np.where(np.isfinite(wt1_val), wt1_val, 0)
                wt2_val = talib.MA(wt1_val, timeperiod=4)
                wt2_val = np.where(np.isfinite(wt2_val), wt2_val, 0)
                indicators['wt1'] = self._safe_value(wt1_val)
                indicators['wt2'] = self._safe_value(wt2_val)

                # ===== 28. Supertrend =====
                m_atr = atr_arr * 3
                hl_avg_st = (high + low) / 2.0
                b_ub = hl_avg_st + m_atr
                b_lb = hl_avg_st - m_atr
                size = len(close)
                ub_arr = np.zeros(size, dtype=np.float64)
                lb_arr = np.zeros(size, dtype=np.float64)
                st_arr = np.zeros(size, dtype=np.float64)
                for i in range(size):
                    if i == 0:
                        ub_arr[i] = b_ub[i]
                        lb_arr[i] = b_lb[i]
                        st_arr[i] = ub_arr[i] if close[i] <= ub_arr[i] else lb_arr[i]
                        continue
                    if b_ub[i] < ub_arr[i - 1] or prev_close[i] > ub_arr[i - 1]:
                        ub_arr[i] = b_ub[i]
                    else:
                        ub_arr[i] = ub_arr[i - 1]
                    if b_lb[i] > lb_arr[i - 1] or prev_close[i] < lb_arr[i - 1]:
                        lb_arr[i] = b_lb[i]
                    else:
                        lb_arr[i] = lb_arr[i - 1]
                    if st_arr[i - 1] == ub_arr[i - 1]:
                        st_arr[i] = ub_arr[i] if close[i] <= ub_arr[i] else lb_arr[i]
                    else:
                        st_arr[i] = lb_arr[i] if close[i] > lb_arr[i] else ub_arr[i]
                indicators['supertrend_ub'] = self._safe_value(ub_arr)
                indicators['supertrend'] = self._safe_value(st_arr)
                indicators['supertrend_lb'] = self._safe_value(lb_arr)

                # ===== 29. DPO =====
                c_m_11 = talib.MA(close, timeperiod=11)
                dpo_arr = np.zeros_like(close)
                dpo_arr[1:] = close[1:] - c_m_11[:-1]
                dpo_arr = np.where(np.isfinite(dpo_arr), dpo_arr, 0)
                indicators['dpo'] = self._safe_value(dpo_arr)
                indicators['dpo_ma'] = self._safe_value(talib.MA(dpo_arr, timeperiod=6))

                # ===== 30. VHF =====
                hcp_lcp = talib.MAX(close, timeperiod=28) - talib.MIN(close, timeperiod=28)
                close_diff = np.zeros_like(close)
                close_diff[1:] = np.abs(close[1:] - close[:-1])
                close_diff_sum = talib.SUM(close_diff, timeperiod=28)
                vhf_val = np.where(close_diff_sum != 0, hcp_lcp / close_diff_sum, 0)
                vhf_val = np.where(np.isfinite(vhf_val), vhf_val, 0)
                indicators['vhf'] = self._safe_value(vhf_val)

                # ===== 31. RVI =====
                open_s1 = np.zeros_like(open_price)
                open_s1[1:] = open_price[:-1]
                open_s2 = np.zeros_like(open_price)
                open_s2[2:] = open_price[:-2]
                open_s3 = np.zeros_like(open_price)
                open_s3[3:] = open_price[:-3]
                close_s2 = np.zeros_like(close)
                close_s2[2:] = close[:-2]
                close_s3 = np.zeros_like(close)
                close_s3[3:] = close[:-3]
                prev_high_s = np.zeros_like(high)
                prev_high_s[1:] = high[:-1]
                prev_low_s = np.zeros_like(low)
                prev_low_s[1:] = low[:-1]
                low_s2 = np.zeros_like(low)
                low_s2[2:] = low[:-2]
                low_s3 = np.zeros_like(low)
                low_s3[3:] = low[:-3]
                high_s2 = np.zeros_like(high)
                high_s2[2:] = high[:-2]
                high_s3 = np.zeros_like(high)
                high_s3[3:] = high[:-3]

                rvi_x = ((close - open_price) +
                          2 * (prev_close - open_s1) +
                          2 * (close_s2 - open_s2) +
                          (close_s3 - open_s3)) / 6
                rvi_y = ((high - low) +
                          2 * (prev_high_s - prev_low_s) +
                          2 * (high_s2 - low_s2) +
                          (high_s3 - low_s3)) / 6
                rvi_ma_x = talib.MA(rvi_x, timeperiod=10)
                rvi_ma_y = talib.MA(rvi_y, timeperiod=10)
                rvi_val = np.where(rvi_ma_y != 0, rvi_ma_x / rvi_ma_y, 0)
                rvi_val = np.where(np.isfinite(rvi_val), rvi_val, 0)
                rvi_signal = np.zeros_like(rvi_val)
                for i in range(3, len(rvi_val)):
                    rvi_signal[i] = (rvi_val[i] + 2 * rvi_val[i-1] + 2 * rvi_val[i-2] + rvi_val[i-3]) / 6
                indicators['rvi'] = self._safe_value(rvi_val)
                indicators['rvi_signal'] = self._safe_value(rvi_signal)

                # ===== 32. FI =====
                fi_arr = np.zeros_like(close)
                fi_arr[1:] = np.diff(close) * volume[1:]
                fi_arr = np.where(np.isfinite(fi_arr), fi_arr, 0)
                indicators['fi'] = self._safe_value(fi_arr)
                indicators['force_2'] = self._safe_value(talib.EMA(fi_arr, timeperiod=2))
                indicators['force_13'] = self._safe_value(talib.EMA(fi_arr, timeperiod=13))

                # ===== 33. ENE =====
                ma10_for_ene = talib.MA(close, timeperiod=10)
                ene_ue = (1 + 11 / 100) * ma10_for_ene
                ene_le = (1 - 9 / 100) * ma10_for_ene
                ene_mid = (ene_ue + ene_le) / 2
                indicators['ene_ue'] = self._safe_value(ene_ue)
                indicators['ene'] = self._safe_value(ene_mid)
                indicators['ene_le'] = self._safe_value(ene_le)

            return indicators

        except Exception as e:
            logger.error(f"计算指标失败: {e}")
            return {}

    def _safe_value(self, arr: np.ndarray) -> float:
        """
        安全获取数组最后一个值，处理NaN和Inf

        :param arr: numpy数组
        :return: 安全的浮点值或None
        """
        try:
            value = arr[-1]
            # 检查是否为NaN或Inf
            if np.isnan(value) or np.isinf(value):
                return None
            return float(value)
        except (IndexError, ValueError, TypeError):
            return None

    def _save_indicator(self, db: Session, trade_date: date, code: str, indicators: Dict[str, Any]):
        """
        保存指标数据到数据库

        :param db: 数据库会话
        :param trade_date: 交易日期
        :param code: 股票代码
        :param indicators: 指标字典
        """
        # 检查是否已存在
        existing = db.query(StockIndicator).filter(
            and_(
                StockIndicator.date == trade_date,
                StockIndicator.code == code
            )
        ).first()

        if existing:
            # 更新
            for key, value in indicators.items():
                if hasattr(existing, key):
                    setattr(existing, key, value)
        else:
            # 创建新记录
            new_indicator = StockIndicator(
                date=trade_date,
                code=code,
                **indicators
            )
            db.add(new_indicator)

    def get_stock_indicators(self, db: Session, code: str, start_date: date = None, end_date: date = None, limit: int = 60) -> List[StockIndicator]:
        """
        获取股票的技术指标数据

        :param db: 数据库会话
        :param code: 股票代码
        :param start_date: 开始日期
        :param end_date: 结束日期
        :param limit: 限制返回数量
        :return: 指标列表
        """
        query = db.query(StockIndicator).filter(StockIndicator.code == code)

        if start_date:
            query = query.filter(StockIndicator.date >= start_date)
        if end_date:
            query = query.filter(StockIndicator.date <= end_date)

        return query.order_by(StockIndicator.date.desc()).limit(limit).all()