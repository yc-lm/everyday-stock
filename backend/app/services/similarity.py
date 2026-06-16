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
    """由平方欧氏距离反算相关系数：r = 1 - d²/(2N)。r∈(-1, 1]。"""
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
    平窗候选行（含 nan）置 inf。"""
    diff = candidates - query
    d2 = np.einsum("ij,ij->i", diff, diff)
    flat = np.isnan(candidates).any(axis=1)
    d2[flat] = np.inf
    return d2
