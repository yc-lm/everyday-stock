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
    q_closes = [10, 11, 12, 13, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4]
    _add_stock(db, "000001", "目标股", q_closes)
    a_closes = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 8, 7, 6, 5, 4, 5, 6, 7, 8, 9]
    _add_stock(db, "000002", "候选A", a_closes, start=date(2023, 6, 1))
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
    for m in res.matches:
        assert len(m.kline) == 10  # 形态段5 + 后续5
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
    q_dates = {k.date for k in res.query.kline}
    for m in res.matches:
        if m.code == "000001":
            assert m.end_date not in q_dates


def test_find_similar_insufficient_history_returns_zero_sample(db_session):
    _setup_data(db_session)
    _reset_cache()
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
