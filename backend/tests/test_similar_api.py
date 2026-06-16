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
    # 目标股仅 15 条数据，window=16 超过其历史长度 → 返回空结果（sample_count==0）
    resp = client.get("/api/stock/similar/000001/", params={"window": 16})
    assert resp.status_code == 200
    assert resp.json()["data"]["sample_count"] == 0


def test_similar_window_out_of_bounds_returns_422(client, db_session):
    _seed(db_session)
    resp = client.get("/api/stock/similar/000001/", params={"window": 121})
    assert resp.status_code == 422


def test_similar_with_volume_ok(client, db_session):
    _seed(db_session)
    resp = client.get("/api/stock/similar/000001/", params={"window": 5, "top_k": 5, "sample_size": 5, "include_volume": "true"})
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["sample_count"] >= 1
    assert len(data["forecast_path"]) == 5
