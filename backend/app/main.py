"""FastAPI 主入口"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from app.config import settings
from app.routers import stock, system, calendar, jobs
from jobs.scheduler import JobScheduler

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# 创建任务调度器
scheduler = JobScheduler()

# 创建 FastAPI 应用
app = FastAPI(
    title="股票数据 API",
    description="股票数据查询和统计 API",
    version="1.0.0",
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(stock.router, prefix=settings.api_prefix)
app.include_router(system.router, prefix=settings.api_prefix)
app.include_router(calendar.router, prefix=settings.api_prefix)
app.include_router(jobs.router, prefix=settings.api_prefix)


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "股票数据 API",
        "docs": "/docs",
        "version": "1.0.0",
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


@app.on_event("startup")
async def startup_event():
    """应用启动事件：启动任务调度器"""
    logger.info("应用启动，启动任务调度器")
    scheduler.start()


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件：停止任务调度器"""
    logger.info("应用关闭，停止任务调度器")
    scheduler.stop()