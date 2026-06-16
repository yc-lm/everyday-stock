"""相似K线搜索引擎。

设计：纯计算 + 进程内缓存。数学函数（本文件上半部分）不依赖 DB，
可直接喂 numpy 数组单测；find_similar() 为编排入口。
"""
import threading
import logging
from datetime import date
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
from sqlalchemy import text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

# ===== 可调常量 =====
HORIZON = 5              # 预测周期（后续交易日数），固定不参数化
PRICE_WEIGHT = 0.7       # 量能开关开启时，价格距离权重
VOLUME_WEIGHT = 0.3      # 量能距离权重
FLAT_EPS = 1e-10         # 判定平窗（std≈0）的阈值


# ============================================================
# 纯数学函数（无 DB 依赖，全部可单测）
# ============================================================

def z_normalize(series: np.ndarray) -> np.ndarray:
    """z 标准化：(x - mean) / std。平窗（std≈0）返回零向量。"""
    arr = np.asarray(series, dtype=float)
    std = arr.std()
    if std < FLAT_EPS:
        return np.zeros_like(arr)
    return (arr - arr.mean()) / std


def correlation_from_distance_sq(d2: float, n: int) -> float:
    """由平方欧氏距离反算相关系数：r = 1 - d²/(2N)。r∈[-1, 1]。"""
    return 1.0 - d2 / (2.0 * n)


def sliding_windows(arr: np.ndarray, n: int) -> np.ndarray:
    """返回所有长度 n 的滑窗视图，shape (num_windows, n)。不足 n 返回空。"""
    a = np.asarray(arr, dtype=float)
    if len(a) < n:
        return np.empty((0, n), dtype=float)
    return np.lib.stride_tricks.sliding_window_view(a, n)


def windowed_znorm(arr: np.ndarray, n: int) -> np.ndarray:
    """对所有长度 n 的滑窗做 z-norm，shape (num_windows, n)。平窗行置 nan。"""
    windows = sliding_windows(arr, n)
    if windows.shape[0] == 0:
        return windows
    means = windows.mean(axis=1, keepdims=True)
    stds = windows.std(axis=1, keepdims=True)
    stds_safe = np.where(stds < FLAT_EPS, np.nan, stds)
    return (windows - means) / stds_safe


def distance_sq(query: np.ndarray, candidates: np.ndarray) -> np.ndarray:
    """查询向量(1D) 与候选矩阵(2D, 每行一个 z-norm 候选)的平方欧氏距离。
    平窗候选行（含 nan）置 inf。
    候选矩阵须由 windowed_znorm 生成（平窗行含 nan）。"""
    diff = candidates - query
    d2 = np.einsum("ij,ij->i", diff, diff)
    flat = np.isnan(candidates).any(axis=1)
    d2[flat] = np.inf
    return d2


# ============================================================
# 聚合统计与预测路径（纯函数）
# ============================================================

def compute_forward_returns(close: np.ndarray, end: int, horizon: int = HORIZON) -> float:
    """结束日 end 的收盘价，horizon 日后的涨跌幅(%)。
    close[end] → close[end+horizon]。
    调用方须保证 end+horizon < len(close)（候选过滤已确保）。"""
    base = close[end]
    future = close[end + horizon]
    if base == 0:
        return 0.0
    return float((future - base) / base * 100.0)


def per_day_relative_returns(close: np.ndarray, end: int, horizon: int = HORIZON) -> list:
    """结束日 end 之后 horizon 日的逐日相对收益 [rel_1…rel_h]，rel_i = close[end+i]/close[end]-1。
    调用方须保证 end+horizon < len(close)（候选过滤已确保）。"""
    base = close[end]
    if base == 0:
        return [0.0] * horizon
    return [float(close[end + i] / base - 1.0) for i in range(1, horizon + 1)]


def aggregate_forecast(returns: list) -> dict:
    """对一批 5 日前向收益(%)做聚合：均值、胜率、样本数、分布。"""
    n = len(returns)
    if n == 0:
        return {"avg_return": 0.0, "win_rate": 0.0, "sample_count": 0,
                "distribution": {"min": 0.0, "p25": 0.0, "median": 0.0, "p75": 0.0, "max": 0.0}}
    arr = np.asarray(returns, dtype=float)
    wins = int((arr > 0).sum())
    q = np.nanpercentile(arr, [0, 25, 50, 75, 100])
    return {
        "avg_return": round(float(arr.mean()), 4),
        "win_rate": round(wins / n, 4),
        "sample_count": n,
        "distribution": {
            "min": round(float(q[0]), 4),
            "p25": round(float(q[1]), 4),
            "median": round(float(q[2]), 4),
            "p75": round(float(q[3]), 4),
            "max": round(float(q[4]), 4),
        },
    }


def build_forecast_path(match_paths: list) -> list:
    """对多个匹配实例的逐日相对收益路径求逐日均值 → 预测相对收益路径。"""
    if not match_paths:
        return []
    arr = np.asarray(match_paths, dtype=float)  # shape (m, horizon)
    mean_path = arr.mean(axis=0)
    return [round(float(x), 6) for x in mean_path]


# ============================================================
# 数据加载与进程内缓存
# ============================================================

@dataclass
class _SeriesBundle:
    """全市场序列缓存（键=最新交易日）。"""
    latest_date: Optional[date] = None
    closes: dict = field(default_factory=dict)    # code -> np.ndarray(收盘价,日期升序)
    volumes: dict = field(default_factory=dict)   # code -> np.ndarray(成交量)
    dates: dict = field(default_factory=dict)     # code -> list[date]（日期升序）
    names: dict = field(default_factory=dict)     # code -> name

    def is_empty(self) -> bool:
        return len(self.closes) == 0


_CACHE: "_SeriesBundle" = _SeriesBundle()
_CACHE_LOCK = threading.Lock()


def _reset_cache() -> None:
    """清空缓存（测试与手动刷新用）。"""
    global _CACHE
    with _CACHE_LOCK:
        _CACHE = _SeriesBundle()


def _load_bundle(db: Session) -> "_SeriesBundle":
    """一条 SQL 全量拉取（按 code, date 升序），分组为每只股票的数组。"""
    def _to_date(v):
        if v is None or isinstance(v, date):
            return v
        # SQLite 以字符串返回 DATE 列，统一转为 date（保证 MatchKline 校验通过）
        try:
            return date.fromisoformat(str(v)[:10])
        except ValueError:
            return None

    rows = db.execute(
        text("SELECT code, date, new_price, volume FROM cn_stock_spot ORDER BY code, date")
    ).fetchall()
    bundle = _SeriesBundle()
    cur_code = None
    closes, volumes, dates = [], [], []
    for code, d_raw, price, vol in rows:
        if code != cur_code:
            if cur_code is not None:
                bundle.closes[cur_code] = np.asarray(closes, dtype=float)
                bundle.volumes[cur_code] = np.asarray(volumes, dtype=float)
                bundle.dates[cur_code] = dates
            cur_code = code
            closes, volumes, dates = [], [], []
        d = _to_date(d_raw)
        closes.append(float(price) if price is not None else np.nan)
        volumes.append(float(vol) if vol is not None else 0.0)
        dates.append(d)
        if d is not None and (bundle.latest_date is None or d > bundle.latest_date):
            bundle.latest_date = d
    if cur_code is not None:
        bundle.closes[cur_code] = np.asarray(closes, dtype=float)
        bundle.volumes[cur_code] = np.asarray(volumes, dtype=float)
        bundle.dates[cur_code] = dates
    from app.models import StockBasic
    for b in db.query(StockBasic).all():
        bundle.names[b.code] = b.name
    return bundle


def _get_bundle(db: Session) -> "_SeriesBundle":
    """取缓存；缓存键=最新交易日，过期（次日 EOD）则重建。"""
    global _CACHE
    probe = db.execute(text("SELECT MAX(date) FROM cn_stock_spot")).scalar()
    with _CACHE_LOCK:
        if _CACHE.is_empty() or _CACHE.latest_date != probe:
            try:
                _CACHE = _load_bundle(db)
            except Exception as e:
                logger.exception("相似K线缓存重建失败：%s", e)
        return _CACHE


# ============================================================
# 编排入口
# ============================================================

def find_similar(
    db: Session,
    code: str,
    window: int = 20,
    top_k: int = 10,
    sample_size: int = 50,
    include_volume: bool = False,
):
    """相似K线主入口。返回 SimilarityResult（schema 对象）。

    步骤：取缓存 → 查询段 z-norm → 遍历每只股票生成候选窗口、算距离 →
    过滤（有后续5日/不与查询段重叠/非平窗）→ 排序 → 统计 + 预测路径。
    """
    from app.schemas.similarity import (
        SimilarityResult, SimilarMatch, MatchKline, ForecastStat, QueryInfo,
    )

    bundle = _get_bundle(db)

    def _empty_result() -> SimilarityResult:
        return SimilarityResult(
            query=QueryInfo(code=code, name=bundle.names.get(code, ""), window=window),
            forecast_path=[],
            forecast=ForecastStat(avg_return=0.0, win_rate=0.0, sample_count=0,
                                  distribution={"min": 0.0, "p25": 0.0, "median": 0.0, "p75": 0.0, "max": 0.0}),
            sample_count=0,
            matches=[],
        )

    if code not in bundle.closes:
        return _empty_result()

    q_close = bundle.closes[code]
    if len(q_close) < window:
        return _empty_result()

    q_window = q_close[-window:]
    q_z = z_normalize(q_window)
    if np.all(q_z == 0):  # 查询段自身是平窗
        return _empty_result()

    # 量能开关：查询段成交量的 z-norm（开启时用于加权距离）
    q_vol_z = None
    if include_volume and code in bundle.volumes:
        q_vol_arr = bundle.volumes[code][-window:]
        if len(q_vol_arr) >= window:
            q_vol_z = z_normalize(q_vol_arr)

    # 查询段日期集合（用于排除本股重叠窗口）
    q_dates = set(bundle.dates[code][-window:])

    # 收集所有候选：(d2, cand_code, end_idx)。d2 为价格距离²；开启量能时加权
    candidates = []
    for cand_code, close in bundle.closes.items():
        n = len(close)
        if n < window + HORIZON:
            continue
        # 需 5 个后续日：end + HORIZON <= n-1 → start i <= n-window-HORIZON
        max_start = n - window - HORIZON
        if max_start < 0:
            continue
        win_z = windowed_znorm(close, window)[: max_start + 1]  # (max_start+1, window)
        if win_z.shape[0] == 0:
            continue
        d2_price = distance_sq(q_z, win_z)  # 形态距离², shape (max_start+1,)

        # 量能加权：d2 = 0.7·d_price² + 0.3·d_vol²（spec §4.4）
        if include_volume and q_vol_z is not None:
            vol = bundle.volumes.get(cand_code)
            if vol is not None and len(vol) >= window + HORIZON:
                vol_z = windowed_znorm(vol, window)[: max_start + 1]
                d2_vol = distance_sq(q_vol_z, vol_z)
                d2 = PRICE_WEIGHT * d2_price + VOLUME_WEIGHT * d2_vol
            else:
                d2 = PRICE_WEIGHT * d2_price  # 缺量能：按价格距离缩放，与加权组同量纲
        else:
            d2 = d2_price

        is_self = (cand_code == code)
        cand_dates = bundle.dates.get(cand_code, [])
        for i in range(max_start + 1):
            d = float(d2[i])
            if not np.isfinite(d):
                continue  # 平窗候选（价格或量能任一为 inf）
            end = i + window - 1
            if is_self and cand_dates:
                w_dates = set(cand_dates[i: i + window])
                if w_dates & q_dates:
                    continue
            candidates.append((d, cand_code, end))

    if not candidates:
        return _empty_result()

    candidates.sort(key=lambda x: x[0])

    stat_pool = candidates[: min(sample_size, len(candidates))]
    show_pool = candidates[: min(top_k, len(candidates))]

    # 聚合统计：对 stat_pool 算每个候选的 5 日前向收益
    returns_for_stat = []
    per_day_paths = []
    for d2, cand_code, end in stat_pool:
        close = bundle.closes[cand_code]
        r5 = compute_forward_returns(close, end, HORIZON)
        returns_for_stat.append(r5)
        per_day_paths.append(per_day_relative_returns(close, end, HORIZON))
    agg = aggregate_forecast(returns_for_stat)
    forecast_path = build_forecast_path(per_day_paths)

    # 构造展示匹配
    matches = []
    for d2, cand_code, end in show_pool:
        close = bundle.closes[cand_code]
        vol = bundle.volumes.get(cand_code)
        cand_dates = bundle.dates.get(cand_code, [])
        sim = correlation_from_distance_sq(d2, window)
        sim_pct = max(0.0, round(sim, 4))
        kline = []
        for j in range(end - window + 1, end + HORIZON + 1):
            kline.append(MatchKline(
                date=cand_dates[j] if j < len(cand_dates) else None,
                close=round(float(close[j]), 4) if j < len(close) else None,
                volume=int(vol[j]) if vol is not None and j < len(vol) else None,
            ))
        r5 = compute_forward_returns(close, end, HORIZON)
        matches.append(SimilarMatch(
            code=cand_code,
            name=bundle.names.get(cand_code, ""),
            end_date=cand_dates[end] if end < len(cand_dates) else None,
            similarity=sim_pct,
            kline=kline,
            return_5d=round(r5, 4),
        ))

    # 查询段 K 线
    q_kline = []
    q_vol = bundle.volumes.get(code)
    q_all_dates = bundle.dates.get(code, [])
    for j in range(len(q_close) - window, len(q_close)):
        q_kline.append(MatchKline(
            date=q_all_dates[j] if j < len(q_all_dates) else None,
            close=round(float(q_close[j]), 4),
            volume=int(q_vol[j]) if q_vol is not None and j < len(q_vol) else None,
        ))

    query = QueryInfo(
        code=code,
        name=bundle.names.get(code, ""),
        end_date=q_all_dates[-1] if q_all_dates else None,
        window=window,
        latest_close=round(float(q_close[-1]), 4),
        kline=q_kline,
    )

    return SimilarityResult(
        query=query,
        forecast_path=forecast_path,
        forecast=ForecastStat(**agg),
        sample_count=agg["sample_count"],
        matches=matches,
    )
