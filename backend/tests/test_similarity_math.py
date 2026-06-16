"""similarity.py 纯数学函数单测。"""
import numpy as np

from app.services.similarity import (
    z_normalize,
    correlation_from_distance_sq,
    sliding_windows,
    windowed_znorm,
    distance_sq,
)


def test_z_normalize_produces_zero_mean_unit_std():
    out = z_normalize(np.array([2.0, 4.0, 6.0, 8.0]))
    assert round(float(out.mean()), 6) == 0.0
    assert round(float(out.std()), 6) == 1.0


def test_z_normalize_flat_returns_zeros():
    """平窗（一字板）std≈0，返回零向量供调用方跳过。"""
    out = z_normalize(np.array([5.0, 5.0, 5.0]))
    assert np.all(out == 0.0)


def test_correlation_from_distance_sq_identical_is_one():
    assert correlation_from_distance_sq(0.0, 20) == 1.0


def test_correlation_from_distance_sq_formula():
    # r = 1 - d^2/(2N): N=20, d^2=10 → r = 1 - 10/40 = 0.75
    assert round(correlation_from_distance_sq(10.0, 20), 6) == 0.75


def test_sliding_windows_shape():
    arr = np.arange(10.0)
    w = sliding_windows(arr, 3)
    assert w.shape == (8, 3)
    assert list(w[0]) == [0.0, 1.0, 2.0]
    assert list(w[-1]) == [7.0, 8.0, 9.0]


def test_sliding_windows_too_short():
    assert sliding_windows(np.arange(2.0), 5).shape == (0, 5)


def test_windowed_znorm_shape_and_validity():
    arr = np.arange(10.0)
    out = windowed_znorm(arr, 3)
    assert out.shape == (8, 3)
    assert round(float(out[0].mean()), 6) == 0.0


def test_windowed_znorm_flat_row_is_nan():
    arr = np.array([1.0, 2.0, 3.0, 3.0, 3.0, 6.0])
    out = windowed_znorm(arr, 3)
    # 窗口 [3,3,3] 在 start index 2 → 行2 应全 nan
    assert np.isnan(out[2]).all()


def test_distance_sq_identical_is_zero():
    q = np.array([1.0, 2.0, 3.0])
    cands = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    d2 = distance_sq(q, cands)
    assert round(float(d2[0]), 6) == 0.0
    assert float(d2[1]) > 0.0


def test_distance_sq_flat_candidate_is_inf():
    q = np.array([1.0, 2.0, 3.0])
    cands = np.array([[1.0, 2.0, 3.0], [np.nan, np.nan, np.nan]])
    d2 = distance_sq(q, cands)
    assert float(d2[1]) == float("inf")
