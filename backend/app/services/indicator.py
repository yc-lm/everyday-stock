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
                start_date = trade_date - timedelta(days=120)  # 获取120天数据确保有足够数据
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
        计算所有技术指标

        :param df: 包含历史数据的DataFrame
        :return: 指标字典
        """
        try:
            # 提取数组
            close = df['close'].values
            high = df['high'].values
            low = df['low'].values
            open_price = df['open'].values
            volume = df['volume'].values

            indicators = {}

            # 1. 均线指标 MA
            indicators['ma5'] = self._safe_value(talib.MA(close, timeperiod=5))
            indicators['ma10'] = self._safe_value(talib.MA(close, timeperiod=10))
            indicators['ma20'] = self._safe_value(talib.MA(close, timeperiod=20))
            indicators['ma60'] = self._safe_value(talib.MA(close, timeperiod=60))

            # 2. MACD指标
            macd, macds, macdh = talib.MACD(close, fastperiod=12, slowperiod=26, signalperiod=9)
            indicators['macd'] = self._safe_value(macd)
            indicators['macds'] = self._safe_value(macds)
            indicators['macdh'] = self._safe_value(macdh)

            # 3. KDJ指标
            slowk, slowd = talib.STOCH(high, low, close,
                                       fastk_period=9,
                                       slowk_period=3,
                                       slowk_matype=0,
                                       slowd_period=3,
                                       slowd_matype=0)
            kdjk = slowk
            kdjd = slowd
            kdjj = 3 * kdjk - 2 * kdjd
            indicators['kdjk'] = self._safe_value(kdjk)
            indicators['kdjd'] = self._safe_value(kdjd)
            indicators['kdjj'] = self._safe_value(kdjj)

            # 4. RSI指标
            indicators['rsi_6'] = self._safe_value(talib.RSI(close, timeperiod=6))
            indicators['rsi_12'] = self._safe_value(talib.RSI(close, timeperiod=12))
            indicators['rsi'] = self._safe_value(talib.RSI(close, timeperiod=14))
            indicators['rsi_24'] = self._safe_value(talib.RSI(close, timeperiod=24))

            # 5. BOLL指标
            upper, middle, lower = talib.BBANDS(close, timeperiod=20, nbdevup=2, nbdevdn=2, matype=0)
            indicators['boll_ub'] = self._safe_value(upper)
            indicators['boll'] = self._safe_value(middle)
            indicators['boll_lb'] = self._safe_value(lower)

            # 6. WR威廉指标
            indicators['wr_6'] = self._safe_value(talib.WILLR(high, low, close, timeperiod=6))
            indicators['wr_10'] = self._safe_value(talib.WILLR(high, low, close, timeperiod=10))

            # 7. CCI指标
            indicators['cci'] = self._safe_value(talib.CCI(high, low, close, timeperiod=14))

            # 8. ATR指标
            indicators['atr'] = self._safe_value(talib.ATR(high, low, close, timeperiod=14))

            # 9. OBV指标
            indicators['obv'] = self._safe_value(talib.OBV(close, volume))

            # 10. 成交量均线
            indicators['vol_5'] = self._safe_value(talib.MA(volume.astype(float), timeperiod=5))
            indicators['vol_10'] = self._safe_value(talib.MA(volume.astype(float), timeperiod=10))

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