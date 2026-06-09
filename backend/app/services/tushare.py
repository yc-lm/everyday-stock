"""Tushare 数据获取服务（简化版）"""
import time
import logging
import tushare as ts
from datetime import date
from typing import Dict, List

from app.config import settings

logger = logging.getLogger(__name__)


class TushareService:
    """Tushare 数据获取服务"""

    # 交易日历缓存（按日期范围）
    _calendar_cache: Dict[str, List[str]] = {}

    def __init__(self):
        # 初始化 Tushare
        if not settings.tushare_token:
            raise ValueError("Tushare Token 未配置")

        ts.set_token(settings.tushare_token)
        self.pro = ts.pro_api()

        # 请求间隔（秒）
        self.request_interval = 0.5  # 增加到0.5秒，更保守

    def _rate_limit(self):
        """限流控制"""
        time.sleep(self.request_interval)

    def _log_api_error(self, endpoint: str, params: dict, error: Exception):
        """统一记录API调用错误，自动识别频率限制"""
        error_msg = str(error)
        if any(kw in error_msg for kw in ["频率", "rate", "limit", "受限", "积分不够"]):
            logger.error(f"[RATE_LIMIT] {endpoint} 接口频率受限 | params={params} | error={error_msg}")
        else:
            logger.error(f"[API_ERROR] {endpoint} 调用失败 | params={params} | error={error_msg}")

    def get_trade_calendar(self, start_date: date, end_date: date) -> list:
        """
        获取交易日历

        :param start_date: 开始日期
        :param end_date: 结束日期
        :return: 交易日列表（YYYY-MM-DD格式）
        """
        # 检查缓存
        cache_key = f"{start_date}_{end_date}"
        if cache_key in self._calendar_cache:
            logger.info(f"[Tushare API] trade_cal 使用缓存: {cache_key}")
            return self._calendar_cache[cache_key]

        try:
            start_str = start_date.strftime("%Y%m%d")
            end_str = end_date.strftime("%Y%m%d")
            params = {"exchange": "SSE", "start_date": start_str, "end_date": end_str, "is_open": "1"}

            logger.info(f"[Tushare API] trade_cal 请求: {start_str} ~ {end_str}")
            df = self.pro.trade_cal(**params)

            self._rate_limit()

            if df.empty:
                logger.warning(f"[Tushare API] trade_cal 返回为空: {start_str} ~ {end_str}")
                return []

            # 转换为 YYYY-MM-DD 格式
            dates = df["cal_date"].tolist()
            result = [d[:4] + "-" + d[4:6] + "-" + d[6:] for d in dates]

            # 缓存结果
            self._calendar_cache[cache_key] = result
            logger.info(f"[Tushare API] trade_cal 返回 {len(result)} 个交易日 (已缓存)")

            return result

        except Exception as e:
            self._log_api_error("trade_cal", {"start": start_date, "end": end_date}, e)
            return []

    def get_daily_quote(self, trade_date: str) -> "pandas.DataFrame":
        """
        获取日线行情数据

        :param trade_date: 交易日期（YYYYMMDD格式）
        :return: DataFrame
        """
        try:
            logger.info(f"[Tushare API] daily 请求: trade_date={trade_date}")
            df = self.pro.daily(trade_date=trade_date)

            self._rate_limit()

            if df is None or df.empty:
                logger.warning(f"[Tushare API] daily 返回为空: trade_date={trade_date}")
            else:
                logger.info(f"[Tushare API] daily 返回 {len(df)} 行, columns={list(df.columns)}")

            return df

        except Exception as e:
            self._log_api_error("daily", {"trade_date": trade_date}, e)
            return None

    def get_daily_basic(self, trade_date: str) -> "pandas.DataFrame":
        """
        获取每日基本面数据（换手率、估值、市值）

        :param trade_date: 交易日期（YYYYMMDD格式）
        :return: DataFrame（包含换手率、估值、市值等字段）
        """
        try:
            logger.info(f"[Tushare API] daily_basic 请求: trade_date={trade_date}")
            df = self.pro.daily_basic(
                trade_date=trade_date,
                fields='ts_code,trade_date,close,turnover_rate,turnover_rate_f,volume_ratio,'
                       'pe,pe_ttm,pb,ps,ps_ttm,dv_ratio,dv_ttm,'
                       'total_share,float_share,free_share,total_mv,circ_mv'
            )

            self._rate_limit()

            if df is None or df.empty:
                logger.warning(f"[Tushare API] daily_basic 返回为空: trade_date={trade_date}")
            else:
                logger.info(f"[Tushare API] daily_basic 返回 {len(df)} 行")

            # 处理数据：将 ts_code 拆分为 code
            if df is not None and not df.empty:
                df['code'] = df['ts_code'].str.split('.').str[0]

            return df

        except Exception as e:
            self._log_api_error("daily_basic", {"trade_date": trade_date}, e)
            return None