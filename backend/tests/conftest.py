"""测试夹具：SQLite 内存数据库 + FastAPI 依赖覆盖。"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db


@pytest.fixture(autouse=True)
def _disable_scheduler(monkeypatch):
    """测试期间禁用后台调度器，避免 TestClient 启动时触发真实定时任务。"""
    from jobs.scheduler import JobScheduler
    monkeypatch.setattr(JobScheduler, "start", lambda self: None)
    monkeypatch.setattr(JobScheduler, "stop", lambda self: None)


def _build_engine():
    """构造跨线程共享的 SQLite 内存库引擎。

    FastAPI 异步端点经线程池执行，普通 ``sqlite:///:memory:`` 在每个线程
    会拿到独立的空库；StaticPool + check_same_thread=False 让所有连接复用
    同一个内存 DB，从而 TestClient 请求与 db_session 看到同一份表与数据。
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return engine


@pytest.fixture()
def db_session():
    """每个测试一个干净的 SQLite 内存库，建全表。"""
    engine = _build_engine()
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
