# 相似K线 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 新增「相似K线」功能——选定股票取最近 N 天收盘价形态，在全市场历史中检索最相似的片段，预测其后续 5 个交易日的走势。

**Architecture:** 后端纯计算服务 `similarity.py`（numpy 向量化 z-norm + 欧氏距离），进程内缓存（键=最新交易日）存全市场原始序列、按查询生成候选窗口；新增 `GET /stock/similar/{code}/` 薄路由。前端新增侧栏菜单页 + 自包含 `SimilarKline.vue`（ECharts）。v1 不建表。前置：用现有 `BackfillService` 回补到 ~3 年。

**Tech Stack:** FastAPI + SQLAlchemy + MySQL（后端），numpy/pandas（已装），pytest + httpx（测试，需新增），Vue 3 + TDesign + ECharts（前端，`echarts/core` 模块化用法）。

**关键实现细节（对 spec 的细化）：** 缓存层存储**每只股票的原始 close/volume 数组 + 日期 + 名称**（约几十 MB），而非预生成的全量候选矩阵（那要 ~600MB）。每次查询用 `np.lib.stride_tricks.sliding_window_view` 对缓存数组现取候选窗口、做 z-norm、算距离——既保留 spec「不重复重拉 4M 行、键=最新交易日」的意图，又控制内存。

**路径约定：** 后端在 `backend/` 下用 `python -m pytest`；前端在 `frontend/` 下用 npm。所有命令默认在仓库根 `D:\everyday-stock`。

---

## Task 0: 测试基础设施

**Files:**
- Modify: `backend/requirements.txt`（追加测试依赖）
- Create: `backend/pytest.ini`
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/conftest.py`

- [ ] **Step 1: 追加测试依赖到 requirements.txt**

在 `backend/requirements.txt` 末尾追加两行（这两个仅测试用，但项目无单独 dev-requirements，沿用现有文件）：

```
pytest>=8.0.0
httpx>=0.27.0
```

- [ ] **Step 2: 创建 pytest.ini**

创建 `backend/pytest.ini`：

```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_functions = test_*
addopts = -q
```

- [ ] **Step 3: 创建 tests 包与 conftest（SQLite 内存夹具 + get_db 覆盖）**

创建 `backend/tests/__init__.py`（空文件）。

创建 `backend/tests/conftest.py`：

```python
"""测试夹具：SQLite 内存数据库 + FastAPI 依赖覆盖。"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db


@pytest.fixture()
def db_session():
    """每个测试一个干净的 SQLite 内存库，建全表。"""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture()
def client(db_session):
    """TestClient，把 get_db 覆盖为指向 SQLite 的依赖。"""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
```

- [ ] **Step 4: 安装依赖并验证收集**

Run（仓库根目录下）:
```bash
cd backend && pip install pytest httpx -q && python -m pytest --collect-only
```
Expected: 收集到 0 个测试，无 ImportError（说明 `app.main`、`app.database` 可正常导入）。

- [ ] **Step 5: Commit**

```bash
git add backend/requirements.txt backend/pytest.ini backend/tests/__init__.py backend/tests/conftest.py
git commit -m "test: add pytest scaffolding with sqlite in-memory fixtures"
```

---

## Task 1: 纯数学函数（z-norm / 滑窗 / 距离）

**Files:**
- Create: `backend/app/services/__init__.py`（若不存在则创建，空文件）
- Create: `backend/app/services/similarity.py`（本任务先写数学函数）
- Test: `backend/tests/test_similarity_math.py`

> 注：`backend/app/services/` 目录已存在（含 backfill.py），`__init__.py` 大概率已有；若已有则跳过该 Create。

- [ ] **Step 1: 写失败测试**

创建 `backend/tests/test_similarity_math.py`：

```python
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
    # 完全相同 → 距离0 → r=1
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
    # 每行应为零均值单位方差
    assert round(float(out[0].mean()), 6) == 0.0


def test_windowed_znorm_flat_row_is_nan():
    # 含一段平窗的序列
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
    """平窗候选行（nan）距离应为 inf，排序时落到最后。"""
    q = np.array([1.0, 2.0, 3.0])
    cands = np.array([[1.0, 2.0, 3.0], [np.nan, np.nan, np.nan]])
    d2 = distance_sq(q, cands)
    assert float(d2[1]) == float("inf")
```

- [ ] **Step 2: 运行确认失败**

Run: `cd backend && python -m pytest tests/test_similarity_math.py -v`
Expected: FAIL（`ModuleNotFoundError: No module named 'app.services.similarity'`）。

- [ ] **Step 3: 写最小实现**

创建 `backend/app/services/similarity.py`：

```python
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
    # 平窗 std≈0 → 置 nan（除以 nan-safe 标量）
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
```

（若 `backend/app/services/__init__.py` 不存在，创建空文件。）

- [ ] **Step 4: 运行确认通过**

Run: `cd backend && python -m pytest tests/test_similarity_math.py -v`
Expected: 10 passed。

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/__init__.py backend/app/services/similarity.py backend/tests/test_similarity_math.py
git commit -m "feat(similar-kline): add pure math functions for z-norm and distance"
```

---

## Task 2: 聚合统计与预测路径函数

**Files:**
- Modify: `backend/app/services/similarity.py`（追加聚合函数）
- Test: `backend/tests/test_similarity_aggregate.py`

- [ ] **Step 1: 写失败测试**

创建 `backend/tests/test_similarity_aggregate.py`：

```python
"""聚合统计与预测路径函数单测。"""
import numpy as np

from app.services.similarity import (
    compute_forward_returns,
    per_day_relative_returns,
    aggregate_forecast,
    build_forecast_path,
)


def test_compute_forward_returns():
    # close[e]=100, close[e+5]=110 → +10%
    close = np.array([100.0, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110.0])
    end = 5  # close[end]=105, close[end+5]=110 → +4.76%
    r = compute_forward_returns(close, end, horizon=5)
    assert round(r, 4) == round((110 - 105) / 105 * 100, 4)


def test_per_day_relative_returns_length5():
    close = np.array([100.0, 105, 110, 115, 120, 125.0])
    rel = per_day_relative_returns(close, end=0, horizon=5)
    assert len(rel) == 5
    # rel_i = close[i]/close[end] - 1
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
```

- [ ] **Step 2: 运行确认失败**

Run: `cd backend && python -m pytest tests/test_similarity_aggregate.py -v`
Expected: FAIL（ImportError：4 个函数未定义）。

- [ ] **Step 3: 追加实现到 similarity.py**

在 `backend/app/services/similarity.py` 末尾追加：

```python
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
```

- [ ] **Step 4: 运行确认通过**

Run: `cd backend && python -m pytest tests/test_similarity_aggregate.py -v`
Expected: 6 passed。

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/similarity.py backend/tests/test_similarity_aggregate.py
git commit -m "feat(similar-kline): add forecast aggregation and prediction-path functions"
```

---

## Task 3: Pydantic 响应 Schema

**Files:**
- Create: `backend/app/schemas/similarity.py`
- Modify: `backend/app/schemas/__init__.py`（导出新模型）

- [ ] **Step 1: 创建 schema 文件**

创建 `backend/app/schemas/similarity.py`：

```python
"""相似K线响应 Schema。"""
from datetime import date
from typing import List, Optional, Dict, Any

from pydantic import BaseModel


class MatchKline(BaseModel):
    """匹配实例的 K 线点（形态段 + 真实后续5日）。"""
    date: Optional[date] = None
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    close: Optional[float] = None
    volume: Optional[int] = None


class SimilarMatch(BaseModel):
    """单个相似匹配实例。"""
    code: str
    name: str
    end_date: Optional[date] = None
    similarity: float            # 0~1
    kline: List[MatchKline]      # 形态段 N 天 + 真实后续 5 日
    return_5d: float             # 该匹配真实后续 5 日收益 %


class ForecastStat(BaseModel):
    """聚合预测统计。"""
    avg_return: float
    win_rate: float
    sample_count: int
    distribution: Dict[str, float]   # {min,p25,median,p75,max}


class QueryInfo(BaseModel):
    """当前股票查询段信息。"""
    code: str
    name: str
    end_date: Optional[date] = None
    window: int
    latest_close: Optional[float] = None
    kline: List[MatchKline] = []     # 当前股最近 N 天真实 K 线


class SimilarityResult(BaseModel):
    """相似K线完整响应。"""
    query: QueryInfo
    forecast_path: List[float]       # 预测后续 1~5 日平均相对收益路径（画虚线）
    forecast: ForecastStat
    sample_count: int
    matches: List[SimilarMatch]      # top_k 个匹配（已按相似度降序）
```

- [ ] **Step 2: 在 schemas/__init__.py 导出**

修改 `backend/app/schemas/__init__.py`：在 `from .indicator import (...)` 之后、`from .job_log import (...)` 之前插入：

```python
from .similarity import (
    MatchKline,
    SimilarMatch,
    ForecastStat,
    QueryInfo,
    SimilarityResult,
)
```

并在 `__all__` 列表中追加（放在 `"JobLogItem"` 之前即可）：

```python
    "MatchKline",
    "SimilarMatch",
    "ForecastStat",
    "QueryInfo",
    "SimilarityResult",
```

- [ ] **Step 3: 验证可导入**

Run: `cd backend && python -c "from app.schemas import SimilarityResult, SimilarMatch, MatchKline, ForecastStat, QueryInfo; print('ok')"`
Expected: 打印 `ok`。

- [ ] **Step 4: Commit**

```bash
git add backend/app/schemas/similarity.py backend/app/schemas/__init__.py
git commit -m "feat(similar-kline): add pydantic response schemas"
```

---

## Task 4: 候选过滤与编排入口 find_similar（含 DB 加载）

**Files:**
- Modify: `backend/app/services/similarity.py`（追加缓存 + 编排）
- Test: `backend/tests/test_similarity_orchestrator.py`

- [ ] **Step 1: 写失败测试（DB 夹具：构造 3 只确定性股票）**

创建 `backend/tests/test_similarity_orchestrator.py`：

```python
"""find_similar 编排逻辑测试（SQLite 内存）。"""
from datetime import date, timedelta

from app.models import StockBasic, StockSpot
from app.services.similarity import find_similar, _reset_cache


def _add_stock(db, code, name, closes, start=date(2024, 1, 1)):
    """插入一只股票：closes 为收盘价序列，每个交易日递增日期。"""
    db.add(StockBasic(code=code, name=name))
    for i, c in enumerate(closes):
        db.add(StockSpot(
            date=start + timedelta(days=i),
            code=code,
            new_price=c,
            open_price=c, high_price=c, low_price=c,
            volume=1000 + i, change_rate=0.0,
        ))
    db.commit()


def _setup_data(db):
    # 目标股 Q：上升后回调的形态（窗口末 N=5 天）
    q_closes = [10, 11, 12, 13, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4]
    _add_stock(db, "000001", "目标股", q_closes)
    # 候选股 A：与 Q 末5天 [8,7,6,5,4] 形态相同，后续5天 [5,6,7,8,9] 反弹
    a_closes = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 8, 7, 6, 5, 4, 5, 6, 7, 8, 9]
    _add_stock(db, "000002", "候选A", a_closes, start=date(2023, 6, 1))
    # 候选股 B：末5天形态不同（持续上涨）
    b_closes = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]
    _add_stock(db, "000003", "候选B", b_closes, start=date(2023, 6, 1))


def test_find_similar_returns_result_and_matches(db_session):
    _setup_data(db_session)
    _reset_cache()
    res = find_similar(db_session, code="000001", window=5, top_k=5, sample_size=5)
    assert res.query.code == "000001"
    assert res.query.window == 5
    assert res.sample_count >= 1
    assert len(res.matches) >= 1
    # 每个匹配的 kline 应为 形态段5 + 后续5 = 10 个点
    for m in res.matches:
        assert len(m.kline) == 10
        assert 0.0 <= m.similarity <= 1.0


def test_find_similar_matches_sorted_by_similarity_desc(db_session):
    _setup_data(db_session)
    _reset_cache()
    res = find_similar(db_session, code="000001", window=5, top_k=5, sample_size=5)
    sims = [m.similarity for m in res.matches]
    assert sims == sorted(sims, reverse=True)


def test_find_similar_excludes_self_overlapping_window(db_session):
    """本股自身的、与查询段重叠的候选窗口不应出现在结果里。"""
    _setup_data(db_session)
    _reset_cache()
    res = find_similar(db_session, code="000001", window=5, top_k=10, sample_size=10)
    # 任何匹配都不能同时 code=000001 且 end_date 落在查询段日期范围内
    q_dates = {k.date for k in res.query.kline}
    for m in res.matches:
        if m.code == "000001":
            assert m.end_date not in q_dates


def test_find_similar_insufficient_history_returns_zero_sample(db_session):
    _setup_data(db_session)
    _reset_cache()
    # 窗口大于该股历史 → 查询股自身历史不足
    res = find_similar(db_session, code="000001", window=100, top_k=5, sample_size=5)
    assert res.sample_count == 0
    assert res.matches == []


def test_find_similar_forecast_path_length(db_session):
    _setup_data(db_session)
    _reset_cache()
    res = find_similar(db_session, code="000001", window=5, top_k=5, sample_size=5)
    assert len(res.forecast_path) == 5


def test_find_similar_with_volume_toggle_runs(db_session):
    """量能开关开启时应正常返回（不抛错、结构与关闭时一致）。"""
    _setup_data(db_session)
    _reset_cache()
    res = find_similar(db_session, code="000001", window=5, top_k=5,
                       sample_size=5, include_volume=True)
    assert res.sample_count >= 1
    assert len(res.matches) >= 1
    assert len(res.forecast_path) == 5
```

> 说明：`db_session` 夹具来自 Task 0 的 conftest。`_reset_cache()` 用于测试间清掉进程内缓存，避免互相污染。

- [ ] **Step 2: 运行确认失败**

Run: `cd backend && python -m pytest tests/test_similarity_orchestrator.py -v`
Expected: FAIL（`find_similar` / `_reset_cache` 未定义）。

- [ ] **Step 3: 追加缓存与编排实现到 similarity.py**

在 `backend/app/services/similarity.py` 末尾追加：

```python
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
    rows = db.execute(
        text("SELECT code, date, new_price, volume FROM cn_stock_spot ORDER BY code, date")
    ).fetchall()
    bundle = _SeriesBundle()
    cur_code = None
    closes, volumes, dates = [], [], []
    for code, d, price, vol in rows:
        if code != cur_code:
            if cur_code is not None:
                bundle.closes[cur_code] = np.asarray(closes, dtype=float)
                bundle.volumes[cur_code] = np.asarray(volumes, dtype=float)
                bundle.dates[cur_code] = dates
            cur_code = code
            closes, volumes, dates = [], [], []
        closes.append(float(price) if price is not None else np.nan)
        volumes.append(float(vol) if vol is not None else 0.0)
        dates.append(d)
        if d is not None and (bundle.latest_date is None or d > bundle.latest_date):
            bundle.latest_date = d
    if cur_code is not None:
        bundle.closes[cur_code] = np.asarray(closes, dtype=float)
        bundle.volumes[cur_code] = np.asarray(volumes, dtype=float)
        bundle.dates[cur_code] = dates
    # 名称映射
    from app.models import StockBasic
    for b in db.query(StockBasic).all():
        bundle.names[b.code] = b.name
    return bundle


def _get_bundle(db: Session) -> "_SeriesBundle":
    """取缓存；缓存键=最新交易日，过期（次日 EOD）则重建。"""
    global _CACHE
    # 探测当前最新交易日（轻量查询）
    probe = db.execute(text("SELECT MAX(date) FROM cn_stock_spot")).scalar()
    with _CACHE_LOCK:
        if _CACHE.is_empty() or _CACHE.latest_date != probe:
            try:
                _CACHE = _load_bundle(db)
            except Exception as e:
                logger.exception("相似K线缓存重建失败：%s", e)
                # 降级：仍返回当前（可能空）缓存，由调用方判空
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
                                  distribution={"min": 0, "p25": 0, "median": 0, "p75": 0, "max": 0}),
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
                d2 = d2_price  # 缺量能 → 仅按价格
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
                # 排除与查询段日期重叠的窗口
                w_dates = set(cand_dates[i: i + window])
                if w_dates & q_dates:
                    continue
            candidates.append((d, cand_code, end))

    if not candidates:
        return _empty_result()

    candidates.sort(key=lambda x: x[0])

    # 统计样本池（取前 sample_size，但不超过候选总数）
    stat_pool = candidates[: min(sample_size, len(candidates))]
    # 展示池（取前 top_k）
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
        # 形态段 [end-window+1 .. end] + 后续5日 [end+1 .. end+5]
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
```

- [ ] **Step 4: 运行确认通过**

Run: `cd backend && python -m pytest tests/test_similarity_orchestrator.py -v`
Expected: 6 passed。

> 若 `test_find_similar_excludes_self_overlapping_window` 因数据恰好无自匹配而通过得过轻，可接受——它断言的是「不出现重叠匹配」这一不变量。

- [ ] **Step 5: 跑全部后端测试确认无回归**

Run: `cd backend && python -m pytest -v`
Expected: 全部 passed（math 10 + aggregate 6 + orchestrator 6 = 22）。

- [ ] **Step 6: Commit**

```bash
git add backend/app/services/similarity.py backend/tests/test_similarity_orchestrator.py
git commit -m "feat(similar-kline): add series cache and find_similar orchestrator"
```

---

## Task 5: 路由端点 GET /stock/similar/{code}/

**Files:**
- Modify: `backend/app/routers/stock.py`（追加端点）
- Test: `backend/tests/test_similar_api.py`

- [ ] **Step 1: 写失败测试（通过 TestClient 打接口）**

创建 `backend/tests/test_similar_api.py`：

```python
"""相似K线接口集成测试。"""
from datetime import date, timedelta

from app.models import StockBasic, StockSpot
from app.services.similarity import _reset_cache


def _seed(db):
    db.add(StockBasic(code="000001", name="目标股"))
    for i, c in enumerate([10, 11, 12, 13, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4]):
        d = date(2024, 1, 1) + timedelta(days=i)
        db.add(StockSpot(date=d, code="000001", new_price=c, volume=1000 + i))
    db.add(StockBasic(code="000002", name="候选A"))
    for i, c in enumerate([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 8, 7, 6, 5, 4, 5, 6, 7, 8, 9]):
        d = date(2023, 6, 1) + timedelta(days=i)
        db.add(StockSpot(date=d, code="000002", new_price=c, volume=1000 + i))
    db.commit()
    _reset_cache()


def test_similar_ok(client, db_session):
    _seed(db_session)
    resp = client.get("/api/stock/similar/000001/", params={"window": 5, "top_k": 5, "sample_size": 5})
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    data = body["data"]
    assert data["query"]["code"] == "000001"
    assert data["sample_count"] >= 1
    assert len(data["matches"]) >= 1
    assert len(data["forecast_path"]) == 5


def test_similar_not_found(client, db_session):
    _reset_cache()
    resp = client.get("/api/stock/similar/999999/")
    assert resp.status_code == 404


def test_similar_insufficient_history(client, db_session):
    _seed(db_session)
    resp = client.get("/api/stock/similar/000001/", params={"window": 999})
    assert resp.status_code == 200
    assert resp.json()["data"]["sample_count"] == 0
```

- [ ] **Step 2: 运行确认失败**

Run: `cd backend && python -m pytest tests/test_similar_api.py -v`
Expected: FAIL（404 或路由不存在）。

- [ ] **Step 3: 在 routers/stock.py 追加端点**

在 `backend/app/routers/stock.py` 顶部 import 区追加（与现有 import 合并）：

```python
from app.services.similarity import find_similar
from app.schemas import (
    # ... 保留已有的导入 ...
    SimilarityResult,
)
```

> 注意：现有 `from app.schemas import (...)` 已存在，只需把 `SimilarityResult` 加进那个括号列表；并新增一行 `from app.services.similarity import find_similar`。

在文件末尾（`/basic/` 端点之后）追加：

```python
@router.get("/similar/{code}/", response_model=ApiResponse)
async def get_similar_kline(
    code: str,
    window: int = Query(20, ge=5, le=120, description="形态窗口 N"),
    top_k: int = Query(10, ge=1, le=50, description="展示匹配数"),
    sample_size: int = Query(50, ge=1, le=500, description="聚合统计取样数"),
    include_volume: bool = Query(False, description="量能开关"),
    db: Session = Depends(get_db),
):
    """相似K线 API：检索全市场历史相似形态，预测后续 5 日。"""
    basic = db.query(StockBasic).filter(StockBasic.code == code).first()
    if not basic:
        raise HTTPException(status_code=404, detail=f"股票代码 {code} 不存在")

    result = find_similar(
        db, code=code, window=window, top_k=top_k,
        sample_size=sample_size, include_volume=include_volume,
    )
    return ApiResponse(code=0, message="success", data=result)
```

- [ ] **Step 4: 运行确认通过**

Run: `cd backend && python -m pytest tests/test_similar_api.py -v`
Expected: 3 passed。

- [ ] **Step 5: 跑全部后端测试 + 启动自检**

Run: `cd backend && python -m pytest -q`
Expected: 全 passed（25 项）。

再快速验证路由注册（不连真实 DB，仅看路由是否存在）：
```bash
cd backend && python -c "from app.main import app; paths=[r.path for r in app.routes]; print(any('similar' in p for p in paths))"
```
Expected: 打印 `True`。

- [ ] **Step 6: Commit**

```bash
git add backend/app/routers/stock.py backend/tests/test_similar_api.py
git commit -m "feat(similar-kline): expose GET /stock/similar/{code}/ endpoint"
```

---

## Task 6: 性能冒烟测试（真实数据集，非硬断言）

**Files:**
- Test: `backend/tests/test_similarity_perf.py`

> 这是一个可选的基准测试：连真实 MySQL，跑一次全量扫描并打印耗时。**默认标记 skip**，手动跑（`--no-skip-perf`）才执行。避免无数据/无 DB 环境下 CI 失败。

- [ ] **Step 1: 写冒烟测试**

创建 `backend/tests/test_similarity_perf.py`：

```python
"""性能冒烟：真实数据集上一次全量扫描的耗时基准（非硬断言，默认跳过）。"""
import os
import time

import pytest

from app.database import SessionLocal
from app.services.similarity import find_similar, _reset_cache


@pytest.mark.skipif(
    not os.environ.get("RUN_PERF_TEST"),
    reason="性能测试默认跳过；设 RUN_PERF_TEST=1 启用，且需真实库有足量数据",
)
def test_full_scan_latency():
    db = SessionLocal()
    try:
        # 取库中任意一只历史最长的股票做查询
        from sqlalchemy import text
        code = db.execute(
            text("SELECT code FROM cn_stock_spot GROUP BY code ORDER BY COUNT(*) DESC LIMIT 1")
        ).scalar()
        if not code:
            pytest.skip("库中无数据")
        _reset_cache()
        t0 = time.time()
        res = find_similar(db, code=code, window=20, top_k=10, sample_size=50)
        dt = time.time() - t0
        print(f"\n[perf] full scan latency={dt:.2f}s sample_count={res.sample_count}")
        # 基准而非硬断言：记录在 30s 内即可
        assert dt < 30.0
    finally:
        db.close()
```

- [ ] **Step 2: 确认默认跳过**

Run: `cd backend && python -m pytest tests/test_similarity_perf.py -v`
Expected: 1 skipped。

- [ ] **Step 3: Commit**

```bash
git add backend/tests/test_similarity_perf.py
git commit -m "test(similar-kline): add optional real-data latency smoke test"
```

> 回补到 3 年数据后，手动验证性能：`cd backend && RUN_PERF_TEST=1 python -m pytest tests/test_similarity_perf.py -v -s`。

---

## Task 7: 前端 API 封装与类型

**Files:**
- Modify: `frontend/src/api/stock.ts`（追加类型与函数）

- [ ] **Step 1: 追加类型与请求函数**

在 `frontend/src/api/stock.ts` 末尾追加：

```ts
// ===== 相似K线 =====

export interface MatchKline {
  date?: string;
  open?: number;
  high?: number;
  low?: number;
  close?: number;
  volume?: number;
}

export interface SimilarMatch {
  code: string;
  name: string;
  end_date?: string;
  similarity: number;
  kline: MatchKline[];
  return_5d: number;
}

export interface ForecastStat {
  avg_return: number;
  win_rate: number;
  sample_count: number;
  distribution: { min: number; p25: number; median: number; p75: number; max: number };
}

export interface QueryInfo {
  code: string;
  name: string;
  end_date?: string;
  window: number;
  latest_close?: number;
  kline: MatchKline[];
}

export interface SimilarityResult {
  query: QueryInfo;
  forecast_path: number[];
  forecast: ForecastStat;
  sample_count: number;
  matches: SimilarMatch[];
}

export interface SimilarKlineParams {
  window?: number;
  top_k?: number;
  sample_size?: number;
  include_volume?: boolean;
}

export function getSimilarKlines(code: string, params: SimilarKlineParams = {}) {
  return request.get<SimilarityResult>(`/api/stock/similar/${code}/`, { params });
}

// 股票基础信息列表（后端 /api/stock/basic/ 返回 StockBasicModel 列表，
// 用于相似K线页的下拉选项）
export interface StockBasicItem {
  code: string;
  name: string;
  industry?: string;
  market?: string;
}

export function getStockBasicList() {
  return request.get<StockBasicItem[]>('/api/stock/basic/');
}
```

- [ ] **Step 2: 类型自检（lint）**

Run: `cd frontend && npx vue-tsc --noEmit 2>&1 | head -20`（若项目无 vue-tsc 脚本则用 lint 兜底）
若报错则修正；无报责通过。
> 若 `package.json` 无 type-check 脚本，退化为 `npm run lint:fix` 后人工确认无新增错误。

- [ ] **Step 3: Commit**

```bash
git add frontend/src/api/stock.ts
git commit -m "feat(similar-kline): add frontend API wrapper and types"
```

---

## Task 8: 前端 SimilarKline.vue 可视化组件

**Files:**
- Create: `frontend/src/components/SimilarKline.vue`

> 复用项目 ECharts 模块化用法（`echarts/core` + `echarts.use`，见 `StockChart.vue`）。组件自包含：输入 `code`，内部请求接口、渲染聚合卡片 + 当前股主视图（实线真实K线 + 虚线预测后续5日）+ 相似画廊（默认展开 top5、其余折叠）。

- [ ] **Step 1: 创建组件文件**

创建 `frontend/src/components/SimilarKline.vue`：

```vue
<template>
  <div class="similar-kline" v-loading="loading">
    <!-- 四态：错误 -->
    <t-alert v-if="error" theme="error" :message="error" style="margin-bottom: 12px" />

    <!-- 四态：样本不足提示 -->
    <t-alert
      v-if="!loading && !error && data && data.sample_count > 0 && data.sample_count < 10"
      theme="warning"
      message="样本不足，结论仅供参考"
      style="margin-bottom: 12px"
    />

    <!-- 四态：空 -->
    <t-alert
      v-if="!loading && !error && data && data.sample_count === 0"
      theme="info"
      message="历史数据不足以进行相似分析（需 N+5 个交易日）"
      style="margin-bottom: 12px"
    />

    <template v-if="data && data.sample_count > 0">
      <!-- 聚合卡片 -->
      <t-row :gutter="12" class="stat-row">
        <t-col :span="4">
          <t-card :bordered="false" class="stat-card highlight">
            <div class="stat-title">预测后续5日 平均</div>
            <div class="stat-value" :class="upDownClass(data.forecast.avg_return)">
              {{ formatPercent(data.forecast.avg_return) }}
            </div>
          </t-card>
        </t-col>
        <t-col :span="4">
          <t-card :bordered="false" class="stat-card">
            <div class="stat-title">上涨概率</div>
            <div class="stat-value">{{ (data.forecast.win_rate * 100).toFixed(0) }}%</div>
          </t-card>
        </t-col>
        <t-col :span="4">
          <t-card :bordered="false" class="stat-card">
            <div class="stat-title">样本数</div>
            <div class="stat-value">{{ data.sample_count }}</div>
          </t-card>
        </t-col>
      </t-row>

      <!-- 当前股主视图：真实K线 + 预测后续5日 -->
      <t-card :bordered="false" title="当前股票：最近形态 + 预测后续5日" class="hero-card">
        <div class="hero-meta">
          最新收盘 <b>{{ data.query.latest_close }}</b> · 预测
          <b :class="upDownClass(data.forecast.avg_return)">{{ formatPercent(data.forecast.avg_return) }}</b>
        </div>
        <div ref="heroRef" class="hero-chart"></div>
      </t-card>

      <!-- 相似画廊 -->
      <t-card :bordered="false" title="相似实例（相似度 高→低 · 形态段 | 真实后续5日）" class="gallery-card">
        <div
          v-for="(m, idx) in visibleMatches"
          :key="`${m.code}-${m.end_date}-${idx}`"
          class="match-row"
          :class="{ top: idx < 5 }"
        >
          <div class="match-meta">
            <div class="match-name">{{ m.name }} {{ m.code }}</div>
            <div class="match-date">{{ m.end_date || '-' }}</div>
            <div class="match-sim">相似度 {{ (m.similarity * 100).toFixed(0) }}%</div>
            <div class="match-ret" :class="upDownClass(m.return_5d)">
              后续5日 {{ formatPercent(m.return_5d) }}
            </div>
          </div>
          <div :ref="el => setSparkRef(el, idx)" class="match-spark"></div>
        </div>

        <div v-if="data.matches.length > 5" class="expand-toggle" @click="expanded = !expanded">
          {{ expanded ? '收起' : `展开更多（还有 ${data.matches.length - 5} 条）` }}
        </div>
      </t-card>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, onUnmounted, nextTick } from 'vue';
import * as echarts from 'echarts/core';
import { LineChart } from 'echarts/charts';
import { GridComponent, TooltipComponent, MarkLineComponent } from 'echarts/components';
import { CanvasRenderer } from 'echarts/renderers';

import { getSimilarKlines, type SimilarityResult, type SimilarMatch } from '@/api/stock';

echarts.use([LineChart, GridComponent, TooltipComponent, MarkLineComponent, CanvasRenderer]);

interface Props {
  code: string;
  window?: number;
  sampleSize?: number;
}
const props = withDefaults(defineProps<Props>(), {
  window: 20,
  sampleSize: 50,
});

const loading = ref(false);
const error = ref('');
const data = ref<SimilarityResult | null>(null);
const expanded = ref(false);

const heroRef = ref<HTMLElement>();
let heroChart: echarts.ECharts | null = null;
const sparkRefs = ref<Array<HTMLElement | undefined>>([]);
const sparkCharts: Array<echarts.ECharts | null> = [];

function setSparkRef(el: Element | undefined, idx: number) {
  sparkRefs.value[idx] = el as HTMLElement | undefined;
}

const visibleMatches = ref<SimilarMatch[]>([]);
watch([data, expanded], () => {
  if (!data.value) {
    visibleMatches.value = [];
    return;
  }
  visibleMatches.value = expanded.value ? data.value.matches : data.value.matches.slice(0, 5);
}, { immediate: true });

function upDownClass(v: number) {
  return v > 0 ? 'up' : v < 0 ? 'down' : '';
}
function formatPercent(v: number) {
  const sign = v > 0 ? '+' : '';
  return `${sign}${v.toFixed(2)}%`;
}

async function fetchData() {
  if (!props.code) return;
  loading.value = true;
  error.value = '';
  try {
    data.value = await getSimilarKlines(props.code, {
      window: props.window,
      top_k: 10,
      sample_size: props.sampleSize,
    });
    await nextTick();
    renderHero();
    renderSparks();
  } catch (e: any) {
    error.value = e?.message || '查询失败';
  } finally {
    loading.value = false;
  }
}

// 主视图：查询段真实收盘(实线) + 预测后续5日(虚线)
function renderHero() {
  if (!heroRef.value || !data.value) return;
  if (!heroChart) heroChart = echarts.init(heroRef.value);

  const w = data.value.query.window;
  const realCloses = data.value.query.kline.map((k) => k.close ?? null);
  const latest = data.value.query.latest_close ?? 0;
  const forecastPath = data.value.forecast_path; // 相对收益 [rel1..rel5]

  // x 轴：形态段用日期(或序号)，预测段接续
  const xData: (string | number)[] = data.value.query.kline.map((k) => k.date ?? '');
  for (let i = 1; i <= forecastPath.length; i++) xData.push(`+${i}`);

  // 真实序列：N 个真实点 + null 占位预测段
  const realSeries = [...realCloses, ...forecastPath.map(() => null)];
  // 预测序列：前 N-1 个 null + 最后真实点作起点 + 5 个预测点
  const forecastPrices: (number | null)[] = new Array(w - 1).fill(null);
  forecastPrices.push(latest);
  for (const rel of forecastPath) forecastPrices.push(latest * (1 + rel));

  heroChart.setOption({
    grid: { left: '6%', right: '4%', top: '8%', bottom: '14%' },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: xData, boundaryGap: false,
             axisLabel: { fontSize: 10 } },
    yAxis: { scale: true },
    series: [
      {
        name: '真实K线', type: 'line', data: realSeries, smooth: true,
        symbol: 'none', lineStyle: { width: 2, color: '#0052d9' },
        markLine: {
          symbol: 'none', silent: true,
          data: [{ xAxis: w - 1, lineStyle: { color: '#999', type: 'dashed' },
                   label: { formatter: '结束日' } }],
        },
      },
      {
        name: '预测后续5日', type: 'line', data: forecastPrices, smooth: true,
        symbol: 'none', lineStyle: { width: 2, type: 'dashed', color: '#e34d59' },
      },
    ],
  }, true);
}

// 迷你图：形态段(实线) + 真实后续5日(虚线)
function renderSparks() {
  if (!data.value) return;
  // 先清理多余旧实例
  while (sparkCharts.length > visibleMatches.value.length) {
    const c = sparkCharts.pop();
    c?.dispose();
  }
  visibleMatches.value.forEach((m, idx) => {
    const el = sparkRefs.value[idx];
    if (!el) return;
    if (!sparkCharts[idx]) sparkCharts[idx] = echarts.init(el);
    const chart = sparkCharts[idx]!;

    const windowLen = data.value!.query.window;
    const all = m.kline; // 形态段 N + 后续5
    const formCloses = all.slice(0, windowLen).map((k) => k.close ?? null);
    const followCloses = all.slice(windowLen).map((k) => k.close ?? null);
    const formSeries = [...formCloses, ...followCloses.map(() => null)];
    const followSeries: (number | null)[] = new Array(windowLen - 1).fill(null);
    followSeries.push(formCloses[formCloses.length - 1]);
    followSeries.push(...followCloses);

    const xData = all.map((_, i) => i);
    chart.setOption({
      grid: { left: 4, right: 4, top: 4, bottom: 4 },
      xAxis: { type: 'category', show: false, data: xData, boundaryGap: false },
      yAxis: { scale: true, show: false },
      series: [
        { type: 'line', data: formSeries, smooth: true, symbol: 'none',
          lineStyle: { width: 1.5, color: '#888' } },
        { type: 'line', data: followSeries, smooth: true, symbol: 'none',
          lineStyle: { width: 1.5, type: 'dashed',
            color: m.return_5d >= 0 ? '#e34d59' : '#26a69a' } },
      ],
    }, true);
  });
}

const resizeAll = () => {
  heroChart?.resize();
  sparkCharts.forEach((c) => c?.resize());
};

watch(() => props.code, fetchData);
watch(() => props.window, fetchData);

onMounted(() => {
  fetchData();
  window.addEventListener('resize', resizeAll);
});
onUnmounted(() => {
  window.removeEventListener('resize', resizeAll);
  heroChart?.dispose();
  sparkCharts.forEach((c) => c?.dispose());
});
</script>

<style lang="less" scoped>
.similar-kline { width: 100%; }
.stat-row { margin-bottom: 12px; }
.stat-card {
  text-align: center;
  .stat-title { font-size: 12px; color: var(--td-text-color-secondary); margin-bottom: 4px; }
  .stat-value { font-size: 22px; font-weight: 600; }
  .stat-value.up { color: var(--td-error-color); }
  .stat-value.down { color: var(--td-success-color); }
  &.highlight { border: 1px solid var(--td-brand-color); }
}
.hero-card, .gallery-card { margin-bottom: 12px; }
.hero-meta { margin-bottom: 8px; font-size: 13px; color: var(--td-text-color-secondary); }
b.up { color: var(--td-error-color); }
b.down { color: var(--td-success-color); }
.hero-chart { width: 100%; height: 260px; }
.match-row {
  display: flex; align-items: center; gap: 12px;
  padding: 8px; border: 1px solid var(--td-border-level-1-color); border-radius: 6px;
  margin-bottom: 6px;
  &.top { background: var(--td-bg-color-container-hover); }
  .match-meta {
    flex: 0 0 150px; font-size: 12px;
    .match-name { font-weight: 600; color: var(--td-text-color-primary); }
    .match-date { color: var(--td-text-color-secondary); }
    .match-sim { color: var(--td-brand-color); }
    .match-ret.up { color: var(--td-error-color); }
    .match-ret.down { color: var(--td-success-color); }
  }
  .match-spark { flex: 1; height: 56px; }
}
.expand-toggle {
  text-align: center; padding: 8px; color: var(--td-brand-color);
  cursor: pointer; border: 1px dashed var(--td-border-level-2-color); border-radius: 6px;
  &:hover { background: var(--td-bg-color-container-hover); }
}
</style>
```

- [ ] **Step 2: lint + 样式校验**

Run: `cd frontend && npm run lint:fix && npm run stylelint:fix`
Expected: 无报错（自动修复后）。若有无法自动修复的错误，按提示修正。

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/SimilarKline.vue
git commit -m "feat(similar-kline): add SimilarKline.vue visualization component"
```

---

## Task 9: 菜单页 + 路由注册

**Files:**
- Create: `frontend/src/pages/stock/similar/index.vue`
- Modify: `frontend/src/router/modules/stock.ts`（加菜单项）

- [ ] **Step 1: 创建菜单页（含股票选择器）**

创建 `frontend/src/pages/stock/similar/index.vue`：

```vue
<template>
  <div class="similar-page">
    <t-card :bordered="false" class="filter-card">
      <t-space>
        <t-select
          v-model="code"
          :options="stockOptions"
          :loading="loadingBasic"
          filterable
          clearable
          placeholder="搜索/选择股票"
          style="width: 320px"
          @change="onCodeChange"
        />
        <t-radio-group v-model="window" variant="default-filled" @change="onWindowChange">
          <t-radio-button value="10">10天</t-radio-button>
          <t-radio-button value="20">20天</t-radio-button>
          <t-radio-button value="30">30天</t-radio-button>
          <t-radio-button value="60">60天</t-radio-button>
        </t-radio-group>
      </t-space>
    </t-card>

    <SimilarKline v-if="code" :code="code" :window="Number(window)" :sample-size="50" />
    <t-card v-else :bordered="false">
      <t-icon name="info-circle" />
      请先选择一只股票
    </t-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';

import SimilarKline from '@/components/SimilarKline.vue';
import { getStockBasicList } from '@/api/stock';

defineOptions({ name: 'StockSimilar' });

const code = ref('');
const window = ref('20');
const stockOptions = ref<{ label: string; value: string }[]>([]);
const loadingBasic = ref(false);

const onCodeChange = () => { /* 选择即触发 SimilarKline 的 watch(code) */ };
const onWindowChange = () => { /* 切换窗口即触发组件 watch(window) */ };

async function loadBasic() {
  loadingBasic.value = true;
  try {
    // 后端 /api/stock/basic/ 直接返回 StockBasicModel 列表 [{code,name,...}]
    const list = await getStockBasicList();
    stockOptions.value = list.map((s) => ({
      label: `${s.name} ${s.code}`,
      value: s.code,
    }));
  } catch (e) {
    console.error('load basic failed', e);
  } finally {
    loadingBasic.value = false;
  }
}

onMounted(loadBasic);
</script>

<style lang="less" scoped>
.similar-page { width: 100%; }
.filter-card { margin-bottom: 12px; }
</style>
```

> 说明：后端 `/api/stock/basic/` 直接返回 `StockBasicModel` 列表（`[{code,name,industry,...}]`，见 `routers/stock.py` 的 `get_stock_basic`）。Task 7 新增的 `getStockBasicList()` 已正确类型化为此列表，本页直接使用。

- [ ] **Step 2: 注册路由菜单项**

修改 `frontend/src/router/modules/stock.ts`，在 `children` 数组里（`list` 之后、`detail` 之前）插入：

```ts
      {
        path: 'similar',
        name: 'stockSimilar',
        component: () => import('@/pages/stock/similar/index.vue'),
        meta: {
          title: {
            zh_CN: '相似K线',
            en_US: 'Similar K-line',
          },
        },
      },
```

- [ ] **Step 3: lint + 类型校验**

Run: `cd frontend && npm run lint:fix`
Expected: 无报错。

- [ ] **Step 4: Commit**

```bash
git add frontend/src/pages/stock/similar/index.vue frontend/src/router/modules/stock.ts
git commit -m "feat(similar-kline): add similar-kline menu page and route"
```

---

## Task 10: 历史数据回补到 ~3 年（前置数据准备）

**Files:**
- Create: `backend/scripts/backfill_3years.py`

> 这是功能可用的前置条件。脚本复用 `BackfillService`，起一个 2023-06 → 今天的回补任务并阻塞等待完成（或后台跑，见日志）。**依赖 Tushare token 与限频，需人工值守/观察日志。**

- [ ] **Step 1: 验证 Tushare token 与可用性**

Run:
```bash
cd backend && python -c "from app.config import settings; print('token_len=', len(settings.tushare_token))"
```
Expected: 打印 `token_len= <非0>`。若为 0，先在 `backend/config/tushare_token.txt` 配置 token。

- [ ] **Step 2: 创建回补脚本**

创建 `backend/scripts/backfill_3years.py`：

```python
"""一次性回补脚本：补到约 3 年前。

用法：cd backend && python scripts/backfill_3years.py
说明：复用 BackfillService，按交易日逐日拉全市场（每日1次 Tushare 调用），
约 600+ 次调用；进度见 backend/data/logs/backfill.log。
"""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal
from app.services.backfill import BackfillService


def main(years: int = 3) -> None:
    db = SessionLocal()
    try:
        end = date.today()
        start = end - timedelta(days=years * 365)
        service = BackfillService()
        task_id = service.create_task(start_date=start, end_date=end)
        print(f"回补任务已创建: {task_id}")
        print(f"区间: {start} ~ {end}")
        print("进度日志: backend/data/logs/backfill.log")
    finally:
        db.close()


if __name__ == "__main__":
    main()
```

> 注意：`BackfillService.create_task` 在后台线程执行（见 backfill.py 设计）。脚本创建任务后即返回，进度写 `backend/data/logs/backfill.log`；完成情况可在现有「系统设置 → 历史数据回补」页面查看，无需在脚本里轮询。

- [ ] **Step 3: 运行回补（人工值守）**

Run:
```bash
cd backend && python scripts/backfill_3years.py
```
然后观察 `backend/data/logs/backfill.log`，等待完成。

> Tushare `daily` 限频因账户积分而异；若中途触发限流，BackfillService 通常已内置重试/间隔。若日志频繁报限流，需在 backfill 服务层加 sleep（本任务范围外，记录到 spec 的待办）。

- [ ] **Step 4: 验证数据深度**

Run:
```bash
cd backend && python -c "from app.database import SessionLocal; from sqlalchemy import text; db=SessionLocal(); print(db.execute(text('SELECT MIN(date), MAX(date), COUNT(DISTINCT date) FROM cn_stock_spot')).fetchone()); db.close()"
```
Expected: `MIN` 约为 2023-06，`MAX` 为今天，`COUNT(DISTINCT date)` ≈ 730+。

- [ ] **Step 5: Commit**

```bash
git add backend/scripts/backfill_3years.py
git commit -m "feat(similar-kline): add 3-year backfill helper script"
```

---

## Task 11: 端到端联调验证

**Files:** 无（验证步骤）

> 使用 `run` 技能启动前后端，人工核对：菜单出现 → 选股 → 看到聚合卡片/主视图/画廊/折叠/四态。

- [ ] **Step 1: 启动前后端**

调用 `run` 技能（或手动 `python start.py`），确认：
- Backend: http://127.0.0.1:8002/docs 出现 `/api/stock/similar/{code}/`
- Frontend: http://localhost:3006 可访问

- [ ] **Step 2: 接口直测**

Run:
```bash
curl -s "http://127.0.0.1:8002/api/stock/similar/000001/?window=20&top_k=10&sample_size=50" | python -m json.tool | head -40
```
Expected: 返回 JSON，含 `query`、`forecast_path`(长度5)、`forecast`、`sample_count`、`matches`。若 `sample_count=0`，确认数据深度是否已回补到位（Task 10）。

- [ ] **Step 3: 前端联调**

在浏览器 http://localhost:3006 → 侧栏「股票数据 → 相似K线」：
- 选一只股票 → 出现聚合卡片、当前股主视图（实线 + 虚线预测）、画廊（top5 展开 + 「展开更多」）
- 切换 10/20/30/60 天窗口 → 结果刷新
- 选一只历史极短的股票 → 出现「样本不足」或空态提示
- 控制台无报错

- [ ] **Step 4: 全量后端测试回归**

Run: `cd backend && python -m pytest -q`
Expected: 全 passed（性能测试 skipped）。

- [ ] **Step 5: 最终提交（如有验证中的小修）**

若联调发现需微调（样式、选项适配等），只提交本功能相关文件（不要 `git add -A`，以免裹入无关改动）：
```bash
git add frontend/src/components/SimilarKline.vue frontend/src/pages/stock/similar/index.vue frontend/src/api/stock.ts
git commit -m "fix(similar-kline): e2e adjustments from manual verification"
```

---

## 自审笔记（spec 覆盖核对）

- §1 目标/用途 → 全任务覆盖（Task 1-9 实现引擎与界面）
- §2 数据回补 → Task 10
- §3 模块划分 → Task 1/3/4/5（后端）、Task 7/8/9（前端）边界一致
- §4 算法 → Task 1（4.1/4.2）、Task 2（4.6/4.7）、Task 4（4.3/4.4/4.5）；`r=1−d²/2N`、量能权重 0.7/0.3（含 `include_volume` 加权实现与测试）、候选过滤三规则均有对应实现与测试
- §5 API/数据流/缓存/错误处理 → Task 4（缓存+降级）、Task 5（404/不足历史/空态）
- §6 前端界面 → Task 8/9（聚合卡片/主视图/画廊 top5 展开折叠/四态/术语）
- §7 测试 → Task 0/1/2/4/5/6（单测+集成+性能冒烟）；前端无既有测试框架，以 lint + 端到端验证（Task 11）替代，已在 spec「实现时确认」预期内
- §8 实现顺序 → 任务序号 0→11 与之一致

自审中已修正：
1. `find_similar` 原先接受了 `include_volume` 但未使用——已补全价格×量能加权距离逻辑（spec §4.4）并加测试。
2. Task 9 原先推迟核实 `/basic/` 返回结构——已确认后端返回 `StockBasicModel` 列表，Task 7 新增 `getStockBasicList()` 正确类型化，Task 9 直接使用，不再有未决项。
3. Task 11 原先 `git add -A` 会裹入无关改动——改为只提交本功能相关文件。
