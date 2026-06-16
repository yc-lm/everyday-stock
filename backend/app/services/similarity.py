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
    close[end] → close[end+horizon]。"""
    base = close[end]
    future = close[end + horizon]
    if base == 0:
        return 0.0
    return float((future - base) / base * 100.0)


def per_day_relative_returns(close: np.ndarray, end: int, horizon: int = HORIZON) -> list:
    """结束日 end 之后 horizon 日的逐日相对收益 [rel_1…rel_h]，rel_i = close[end+i]/close[end]-1。"""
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
