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
