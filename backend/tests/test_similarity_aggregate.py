"""聚合统计与预测路径函数单测。"""
import numpy as np

from app.services.similarity import (
    compute_forward_returns,
    per_day_relative_returns,
    aggregate_forecast,
    build_forecast_path,
)


def test_compute_forward_returns():
    # close[end]=105, close[end+5]=110 → +4.76%
    close = np.array([100.0, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110.0])
    end = 5
    r = compute_forward_returns(close, end, horizon=5)
    assert round(r, 4) == round((110 - 105) / 105 * 100, 4)


def test_per_day_relative_returns_length5():
    close = np.array([100.0, 105, 110, 115, 120, 125.0])
    rel = per_day_relative_returns(close, end=0, horizon=5)
    assert len(rel) == 5
    assert round(rel[0], 4) == round(105 / 100 - 1, 4)
    assert round(rel[4], 4) == round(125 / 100 - 1, 4)


def test_aggregate_forecast_stats():
    returns = [2.0, -1.0, 3.0, 0.5, -2.0]  # mean=0.5, win=3/5=0.6
    agg = aggregate_forecast(returns)
    assert round(agg["avg_return"], 4) == 0.5
    assert round(agg["win_rate"], 4) == 0.6
    assert agg["sample_count"] == 5
    for key in ("min", "p25", "median", "p75", "max"):
        assert key in agg["distribution"]


def test_aggregate_forecast_empty():
    agg = aggregate_forecast([])
    assert agg["avg_return"] == 0.0
    assert agg["win_rate"] == 0.0
    assert agg["sample_count"] == 0


def test_build_forecast_path_averages_per_day():
    paths = [
        [0.01, 0.02, 0.03, 0.04, 0.05],
        [0.03, 0.03, 0.03, 0.03, 0.03],
    ]
    path = build_forecast_path(paths)
    assert len(path) == 5
    assert round(path[0], 5) == round((0.01 + 0.03) / 2, 5)
    assert round(path[4], 5) == round((0.05 + 0.03) / 2, 5)


def test_build_forecast_path_empty():
    assert build_forecast_path([]) == []
