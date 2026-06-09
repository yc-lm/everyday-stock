# 股票技术指标系统实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现完整的技术指标系统，包括数据存储、指标计算、定时任务、API接口和前端展示

**Architecture:** 
- 数据层：3个新表（daily_basic, indicators, job_logs）
- 计算层：基于talib的技术指标计算服务
- 调度层：APScheduler统一管理定时任务
- API层：4个接口（详情修改、基本面、指标、日志）
- 前端层：详情页改造 + K线图改造 + 任务日志页

**Tech Stack:** FastAPI, SQLAlchemy, talib, APScheduler, Vue3, ECharts, TDesign

---

## 文件结构映射

### 新建文件
```
backend/app/models/daily_basic.py         - 基本面数据模型
backend/app/models/indicator.py           - 技术指标模型
backend/app/models/job_log.py             - 任务日志模型
backend/app/schemas/daily_basic.py        - 基本面数据Schema
backend/app/schemas/indicator.py          - 指标数据Schema
backend/app/schemas/job_log.py            - 日志数据Schema
backend/app/services/indicator.py         - 指标计算服务
backend/app/routers/system.py             - 系统管理接口
backend/jobs/scheduler.py                 - APScheduler配置
backend/jobs/jobs_config.yaml             - 任务配置文件
backend/jobs/tasks/base_task.py           - 任务基类
backend/jobs/tasks/fetch_daily_basic.py   - 基本面数据获取任务
backend/jobs/tasks/calculate_indicators.py - 指标计算任务
backend/scripts/init_tables.py            - 数据库表初始化脚本
backend/tests/test_indicator.py           - 指标计算测试
frontend/src/api/basic.ts                 - 基本面数据API
frontend/src/api/indicator.ts             - 技术指标API
frontend/src/api/job_log.ts               - 任务日志API
frontend/src/pages/system/logs/index.vue  - 任务日志页面
frontend/src/router/modules/system.ts     - 系统模块路由
```

### 修改文件
```
backend/app/models/__init__.py            - 导入新模型
backend/app/schemas/__init__.py           - 导入新Schema
backend/app/schemas/stock.py              - 修改StockDetail字段名
backend/app/routers/stock.py              - 修改详情接口返回结构
backend/app/services/tushare.py           - 添加get_daily_basic方法
frontend/src/api/stock.ts                 - 修改字段映射
frontend/src/pages/stock/detail/index.vue - 调整数据结构
frontend/src/components/StockChart.vue    - 接收后端均线数据
frontend/src/router/modules/index.ts      - 添加system路由模块
```

---

## Task 1: 创建数据库表和模型

### Step 1: 创建基本面数据模型

**文件：** `backend/app/models/daily_basic.py`

```python
"""股票每日基本面数据模型"""
from sqlalchemy import Column, String, Float, BigInteger, Date, Index
from app.database import Base


class StockDailyBasic(Base):
    """股票每日基本面数据表"""
    __tablename__ = 'cn_stock_daily_basic'
    
    trade_date = Column(Date, nullable=False, primary_key=True, comment='交易日期')
    ts_code = Column(String(10), nullable=False, primary_key=True, comment='TS股票代码')
    code = Column(String(6), index=True, comment='股票代码')
    
    # 价格数据
    close = Column(Float, comment='当日收盘价')
    
    # 换手率相关
    turnover_rate = Column(Float, comment='换手率（%）')
    turnover_rate_f = Column(Float, comment='换手率（自由流通股）')
    volume_ratio = Column(Float, comment='量比')
    
    # 估值指标
    pe = Column(Float, comment='市盈率')
    pe_ttm = Column(Float, comment='市盈率TTM')
    pb = Column(Float, comment='市净率')
    ps = Column(Float, comment='市销率')
    ps_ttm = Column(Float, comment='市销率TTM')
    dv_ratio = Column(Float, comment='股息率（%）')
    dv_ttm = Column(Float, comment='股息率TTM（%）')
    
    # 股本结构
    total_share = Column(BigInteger, comment='总股本（万股）')
    float_share = Column(BigInteger, comment='流通股本（万股）')
    free_share = Column(BigInteger, comment='自由流通股本（万股）')
    
    # 市值数据
    total_mv = Column(BigInteger, comment='总市值（万元）')
    circ_mv = Column(BigInteger, comment='流通市值（万元）')
    
    __table_args__ = (
        Index('idx_code', 'code'),
        Index('idx_trade_date', 'trade_date'),
    )
```

- [ ] **Step 2: 创建技术指标模型**

**文件：** `backend/app/models/indicator.py`

```python
"""股票技术指标数据模型"""
from sqlalchemy import Column, String, Float, Date, Index
from app.database import Base


class StockIndicator(Base):
    """股票技术指标数据表"""
    __tablename__ = 'cn_stock_indicators'
    
    date = Column(Date, nullable=False, primary_key=True, comment='交易日期')
    code = Column(String(6), nullable=False, primary_key=True, comment='股票代码')
    
    # 均线指标
    ma5 = Column(Float, comment='5日均线')
    ma10 = Column(Float, comment='10日均线')
    ma20 = Column(Float, comment='20日均线')
    ma60 = Column(Float, comment='60日均线')
    
    # MACD指标
    macd = Column(Float, comment='DIF线')
    macds = Column(Float, comment='DEA线')
    macdh = Column(Float, comment='MACD柱')
    
    # KDJ指标
    kdjk = Column(Float, comment='K值')
    kdjd = Column(Float, comment='D值')
    kdjj = Column(Float, comment='J值')
    
    # RSI指标
    rsi_6 = Column(Float, comment='6日RSI')
    rsi_12 = Column(Float, comment='12日RSI')
    rsi = Column(Float, comment='14日RSI')
    rsi_24 = Column(Float, comment='24日RSI')
    
    # BOLL指标
    boll_ub = Column(Float, comment='布林上轨')
    boll = Column(Float, comment='布林中轨')
    boll_lb = Column(Float, comment='布林下轨')
    
    # 其他指标
    wr_6 = Column(Float, comment='6日威廉指标')
    wr_10 = Column(Float, comment='10日威廉指标')
    cci = Column(Float, comment='顺势指标')
    atr = Column(Float, comment='均幅指标')
    obv = Column(Float, comment='能量潮指标')
    
    # 成交量均线
    vol_5 = Column(Float, comment='5日成交量均线')
    vol_10 = Column(Float, comment='10日成交量均线')
    
    __table_args__ = (
        Index('idx_code_date', 'code', 'date'),
    )
```

- [ ] **Step 3: 创建任务日志模型**

**文件：** `backend/app/models/job_log.py`

```python
"""任务执行日志模型"""
from sqlalchemy import Column, String, Integer, Float, DateTime, Text
from app.database import Base


class JobLog(Base):
    """定时任务执行日志表"""
    __tablename__ = 'cn_job_logs'
    
    id = Column(Integer, autoincrement=True, primary_key=True, comment='日志ID')
    job_name = Column(String(50), nullable=False, index=True, comment='任务名称')
    job_type = Column(String(20), comment='任务类型')
    start_time = Column(DateTime, nullable=False, index=True, comment='开始时间')
    end_time = Column(DateTime, comment='结束时间')
    duration = Column(Float, comment='执行时长（秒）')
    status = Column(String(20), nullable=False, index=True, comment='执行状态')
    success_count = Column(Integer, default=0, comment='成功记录数')
    error_count = Column(Integer, default=0, comment='失败记录数')
    error_message = Column(Text, comment='错误信息')
    log_detail = Column(Text, comment='详细日志')
```

- [ ] **Step 4: 导入新模型**

**文件：** `backend/app/models/__init__.py`

```python
"""数据库模型导出"""
from app.models.stock import StockBasic, StockSpot
from app.models.daily_basic import StockDailyBasic
from app.models.indicator import StockIndicator
from app.models.job_log import JobLog

__all__ = [
    'StockBasic',
    'StockSpot',
    'StockDailyBasic',
    'StockIndicator',
    'JobLog',
]
```

- [ ] **Step 5: 创建数据库表初始化脚本**

**文件：** `backend/scripts/init_tables.py`

```python
"""初始化数据库表脚本"""
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import engine, Base
from app.models import StockBasic, StockSpot, StockDailyBasic, StockIndicator, JobLog
import logging

logging.basicConfig(level=logging.INFO)


def init_tables():
    """创建所有数据库表"""
    logging.info("开始创建数据库表...")
    
    try:
        # 创建所有表
        Base.metadata.create_all(bind=engine)
        
        logging.info("数据库表创建成功")
        
        # 检查表是否创建
        from sqlalchemy import inspect
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        logging.info(f"当前数据库表: {tables}")
        
        required_tables = [
            'cn_stock_basic',
            'cn_stock_spot',
            'cn_stock_daily_basic',
            'cn_stock_indicators',
            'cn_job_logs'
        ]
        
        for table in required_tables:
            if table in tables:
                logging.info(f"✓ 表 {table} 已创建")
            else:
                logging.warning(f"✗ 表 {table} 创建失败")
        
    except Exception as e:
        logging.error(f"创建数据库表失败: {e}")
        raise


if __name__ == '__main__':
    init_tables()
```

- [ ] **Step 6: 运行初始化脚本**

运行命令：
```bash
cd E:/everyday-stock/backend
python scripts/init_tables.py
```

预期输出：
```
开始创建数据库表...
数据库表创建成功
当前数据库表: ['cn_stock_basic', 'cn_stock_spot', 'cn_stock_daily_basic', 'cn_stock_indicators', 'cn_job_logs']
✓ 表 cn_stock_basic 已创建
✓ 表 cn_stock_spot 已创建
✓ 表 cn_stock_daily_basic 已创建
✓ 表 cn_stock_indicators 已创建
✓ 表 cn_job_logs 已创建
```

- [ ] **Step 7: 提交代码**

```bash
cd E:/everyday-stock
git add backend/app/models/daily_basic.py backend/app/models/indicator.py backend/app/models/job_log.py backend/app/models/__init__.py backend/scripts/init_tables.py
git commit -m "feat: create database models for daily_basic, indicators and job_logs"
```

---

## Task 2: 创建Pydantic Schema定义

### Step 1: 创建基本面数据Schema

**文件：** `backend/app/schemas/daily_basic.py`

```python
"""基本面数据Schema"""
from pydantic import BaseModel
from datetime import date
from typing import Optional, List


class DailyBasicItem(BaseModel):
    """单日基本面数据"""
    date: date
    close: Optional[float] = None
    turnover_rate: Optional[float] = None
    turnover_rate_f: Optional[float] = None
    volume_ratio: Optional[float] = None
    pe: Optional[float] = None
    pe_ttm: Optional[float] = None
    pb: Optional[float] = None
    ps: Optional[float] = None
    ps_ttm: Optional[float] = None
    dv_ratio: Optional[float] = None
    dv_ttm: Optional[float] = None
    total_share: Optional[int] = None
    float_share: Optional[int] = None
    free_share: Optional[int] = None
    total_mv: Optional[int] = None
    circ_mv: Optional[int] = None
    
    class Config:
        from_attributes = True


class LatestBasic(BaseModel):
    """最新基本面数据"""
    turnover_rate: Optional[float] = None
    pe: Optional[float] = None
    pb: Optional[float] = None
    total_mv: Optional[int] = None


class StockBasicData(BaseModel):
    """股票基本面数据响应"""
    basic: dict
    daily_basic: List[DailyBasicItem]
    latest: LatestBasic
```

- [ ] **Step 2: 创建技术指标Schema**

**文件：** `backend/app/schemas/indicator.py`

```python
"""技术指标数据Schema"""
from pydantic import BaseModel
from datetime import date
from typing import Optional, List


class IndicatorItem(BaseModel):
    """单日指标数据"""
    date: date
    ma5: Optional[float] = None
    ma10: Optional[float] = None
    ma20: Optional[float] = None
    ma60: Optional[float] = None
    macd: Optional[float] = None
    macds: Optional[float] = None
    macdh: Optional[float] = None
    kdjk: Optional[float] = None
    kdjd: Optional[float] = None
    kdjj: Optional[float] = None
    rsi_6: Optional[float] = None
    rsi_12: Optional[float] = None
    rsi: Optional[float] = None
    rsi_24: Optional[float] = None
    boll_ub: Optional[float] = None
    boll: Optional[float] = None
    boll_lb: Optional[float] = None
    
    class Config:
        from_attributes = True


class StockIndicatorsData(BaseModel):
    """股票技术指标数据响应"""
    basic: dict
    indicators: List[IndicatorItem]
```

- [ ] **Step 3: 创建任务日志Schema**

**文件：** `backend/app/schemas/job_log.py`

```python
"""任务日志Schema"""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class JobLogItem(BaseModel):
    """任务日志项"""
    id: int
    job_name: str
    job_type: Optional[str] = None
    start_time: datetime
    end_time: Optional[datetime] = None
    duration: Optional[float] = None
    status: str
    success_count: int
    error_count: int
    error_message: Optional[str] = None
    
    class Config:
        from_attributes = True


class JobLogListData(BaseModel):
    """任务日志列表响应"""
    total: int
    page: int
    page_size: int
    logs: List[JobLogItem]
```

- [ ] **Step 4: 导出新Schema**

**文件：** `backend/app/schemas/__init__.py`

```python
"""Schema导出"""
from app.schemas.stock import (
    ApiResponse,
    StockBasicModel,
    StockSpotModel,
    StockListData,
    DashboardData,
    StockDetailData,
    StockStats,
)
from app.schemas.daily_basic import DailyBasicItem, LatestBasic, StockBasicData
from app.schemas.indicator import IndicatorItem, StockIndicatorsData
from app.schemas.job_log import JobLogItem, JobLogListData

__all__ = [
    'ApiResponse',
    'StockBasicModel',
    'StockSpotModel',
    'StockListData',
    'DashboardData',
    'StockDetailData',
    'StockStats',
    'DailyBasicItem',
    'LatestBasic',
    'StockBasicData',
    'IndicatorItem',
    'StockIndicatorsData',
    'JobLogItem',
    'JobLogListData',
]
```

- [ ] **Step 5: 提交代码**

```bash
cd E:/everyday-stock
git add backend/app/schemas/daily_basic.py backend/app/schemas/indicator.py backend/app/schemas/job_log.py backend/app/schemas/__init__.py
git commit -m "feat: add pydantic schemas for daily_basic, indicators and job_logs"
```

---

## Task 3: 扩展TushareService获取基本面数据

### Step 1: 添加get_daily_basic方法

**文件：** `backend/app/services/tushare.py`（修改）

在现有 `TushareService` 类中添加方法：

```python
def get_daily_basic(self, trade_date: str) -> "pandas.DataFrame":
    """
    获取每日基本面数据（换手率、估值、市值）
    
    :param trade_date: 交易日期（YYYYMMDD格式）
    :return: DataFrame（包含换手率、估值、市值等字段）
    """
    try:
        df = self.pro.daily_basic(
            trade_date=trade_date,
            fields='ts_code,trade_date,close,turnover_rate,turnover_rate_f,volume_ratio,'
                   'pe,pe_ttm,pb,ps,ps_ttm,dv_ratio,dv_ttm,'
                   'total_share,float_share,free_share,total_mv,circ_mv'
        )
        
        self._rate_limit()
        
        # 处理数据：将 ts_code 拆分为 code
        if df is not None and not df.empty:
            df['code'] = df['ts_code'].str.split('.').str[0]
        
        return df
        
    except Exception as e:
        logger.error(f"获取基本面数据失败 {trade_date}: {e}")
        return None
```

- [ ] **Step 2: 提交代码**

```bash
cd E:/everyday-stock
git add backend/app/services/tushare.py
git commit -m "feat: add get_daily_basic method to TushareService"
```

---

## Task 4: 创建技术指标计算服务

### Step 1: 安装talib依赖

**文件：** `backend/requirements.txt`（修改）

添加依赖：
```
talib==0.4.28
APScheduler==3.10.1
pyyaml==6.0
```

- [ ] **Step 2: 安装依赖包**

运行命令：
```bash
cd E:/everyday-stock/backend
pip install -r requirements.txt
```

注意：talib需要先安装C库，Windows用户参考：https://mrjbq7.github.io/ta-lib/install.html

- [ ] **Step 3: 创建指标计算服务**

**文件：** `backend/app/services/indicator.py`

```python
"""技术指标计算服务"""
import pandas as pd
import numpy as np
import talib
import logging
from typing import List
from sqlalchemy.orm import Session
from app.models import StockDailyBasic, StockIndicator
from datetime import datetime

logger = logging.getLogger(__name__)


class IndicatorService:
    """技术指标计算服务"""
    
    def calculate_indicators(self, db: Session, trade_date: str) -> dict:
        """
        计算指定日期所有股票的技术指标
        
        :param db: 数据库会话
        :param trade_date: 交易日期（YYYY-MM-DD格式）
        :return: 计算结果统计
        """
        logger.info(f"开始计算 {trade_date} 的技术指标")
        
        # 获取指定日期的基本面数据
        daily_basic_data = db.query(StockDailyBasic).filter(
            StockDailyBasic.trade_date == trade_date
        ).all()
        
        if not daily_basic_data:
            logger.warning(f"未找到 {trade_date} 的基本面数据")
            return {'success_count': 0, 'error_count': 0}
        
        # 按股票代码分组，获取历史数据用于计算
        success_count = 0
        error_count = 0
        
        for basic in daily_basic_data:
            try:
                # 获取该股票的历史数据（至少60天用于计算ma60）
                history_data = db.query(StockDailyBasic).filter(
                    StockDailyBasic.code == basic.code,
                    StockDailyBasic.trade_date <= trade_date
                ).order_by(StockDailyBasic.trade_date.desc()).limit(60).all()
                
                if len(history_data) < 5:
                    logger.warning(f"股票 {basic.code} 历史数据不足，跳过计算")
                    continue
                
                # 转换为DataFrame
                df = pd.DataFrame([{
                    'date': item.trade_date,
                    'close': item.close,
                    'volume': item.total_share * 10000 if item.total_share else 0  # 万股转股
                } for item in reversed(history_data)])
                
                # 计算指标
                indicators = self._calculate_all_indicators(df)
                
                # 保存到数据库
                indicator_record = StockIndicator(
                    date=basic.trade_date,
                    code=basic.code,
                    **indicators
                )
                
                # 检查是否已存在，如果存在则更新
                existing = db.query(StockIndicator).filter(
                    StockIndicator.date == basic.trade_date,
                    StockIndicator.code == basic.code
                ).first()
                
                if existing:
                    # 更新
                    for key, value in indicators.items():
                        setattr(existing, key, value)
                else:
                    # 新增
                    db.add(indicator_record)
                
                success_count += 1
                
            except Exception as e:
                logger.error(f"计算股票 {basic.code} 指标失败: {e}")
                error_count += 1
                continue
        
        # 提交数据库更改
        db.commit()
        
        logger.info(f"指标计算完成：成功 {success_count}，失败 {error_count}")
        
        return {
            'success_count': success_count,
            'error_count': error_count,
            'detail': f"计算日期: {trade_date}\n成功: {success_count}\n失败: {error_count}"
        }
    
    def _calculate_all_indicators(self, df: pd.DataFrame) -> dict:
        """
        计算所有技术指标
        
        :param df: 包含close和volume的DataFrame
        :return: 指标字典
        """
        close = df['close'].values
        volume = df['volume'].values
        
        indicators = {}
        
        # 均线指标
        with np.errstate(divide='ignore', invalid='ignore'):
            indicators['ma5'] = self._safe_value(talib.MA(close, timeperiod=5))
            indicators['ma10'] = self._safe_value(talib.MA(close, timeperiod=10))
            indicators['ma20'] = self._safe_value(talib.MA(close, timeperiod=20))
            indicators['ma60'] = self._safe_value(talib.MA(close, timeperiod=60))
            
            # MACD指标
            macd, macds, macdh = talib.MACD(close, fastperiod=12, slowperiod=26, signalperiod=9)
            indicators['macd'] = self._safe_value(macd)
            indicators['macds'] = self._safe_value(macds)
            indicators['macdh'] = self._safe_value(macdh)
            
            # KDJ指标（参考my-stock的实现）
            kdjk, kdjd = talib.STOCH(
                df['high'].values if 'high' in df else close,
                df['low'].values if 'low' in df else close,
                close,
                fastk_period=9,
                slowk_period=5,
                slowk_matype=1,
                slowd_period=5,
                slowd_matype=1
            )
            indicators['kdjk'] = self._safe_value(kdjk)
            indicators['kdjd'] = self._safe_value(kdjd)
            indicators['kdjj'] = self._safe_value(3 * kdjk - 2 * kdjd)
            
            # RSI指标
            indicators['rsi_6'] = self._safe_value(talib.RSI(close, timeperiod=6))
            indicators['rsi_12'] = self._safe_value(talib.RSI(close, timeperiod=12))
            indicators['rsi'] = self._safe_value(talib.RSI(close, timeperiod=14))
            indicators['rsi_24'] = self._safe_value(talib.RSI(close, timeperiod=24))
            
            # BOLL指标
            boll_ub, boll, boll_lb = talib.BBANDS(close, timeperiod=20, nbdevup=2, nbdevdn=2)
            indicators['boll_ub'] = self._safe_value(boll_ub)
            indicators['boll'] = self._safe_value(boll)
            indicators['boll_lb'] = self._safe_value(boll_lb)
            
            # 其他指标
            indicators['wr_6'] = self._safe_value(talib.WILLR(
                df['high'].values if 'high' in df else close,
                df['low'].values if 'low' in df else close,
                close,
                timeperiod=6
            ))
            indicators['wr_10'] = self._safe_value(talib.WILLR(
                df['high'].values if 'high' in df else close,
                df['low'].values if 'low' in df else close,
                close,
                timeperiod=10
            ))
            
            indicators['cci'] = self._safe_value(talib.CCI(
                df['high'].values if 'high' in df else close,
                df['low'].values if 'low' in df else close,
                close,
                timeperiod=14
            ))
            
            indicators['atr'] = self._safe_value(talib.ATR(
                df['high'].values if 'high' in df else close,
                df['low'].values if 'low' in df else close,
                close,
                timeperiod=14
            ))
            
            indicators['obv'] = self._safe_value(talib.OBV(close, volume))
            
            # 成交量均线
            indicators['vol_5'] = self._safe_value(talib.MA(volume, timeperiod=5))
            indicators['vol_10'] = self._safe_value(talib.MA(volume, timeperiod=10))
        
        return indicators
    
    def _safe_value(self, arr: np.ndarray) -> float:
        """安全获取数组最后一个值，处理NaN和Inf"""
        if arr is None or len(arr) == 0:
            return None
        
        value = arr[-1]
        
        if np.isnan(value) or np.isinf(value):
            return None
        
        return float(value)
```

- [ ] **Step 4: 提交代码**

```bash
cd E:/everyday-stock
git add backend/requirements.txt backend/app/services/indicator.py
git commit -m "feat: add indicator calculation service with talib"
```

---

## Task 5: 创建任务调度系统

### Step 1: 创建任务配置文件

**文件：** `backend/jobs/jobs_config.yaml`

```yaml
# 定时任务配置文件

tasks:
  # 盘中实时数据获取（上午）
  fetch_realtime_morning:
    type: cron
    schedule: "0 10 * * 1-5"  # 每交易日10:00
    enabled: true
    description: "上午盘中实时数据"
    
  # 盘中实时数据获取（下午）
  fetch_realtime_afternoon:
    type: cron
    schedule: "30 13 * * 1-5"  # 每交易日13:30
    enabled: true
    description: "下午盘中实时数据"
    
  # 收盘后完整数据获取
  fetch_daily_basic:
    type: cron
    schedule: "10 15 * * 1-5"  # 每交易日15:10
    enabled: true
    description: "获取完整基本面数据并计算指标"
```

- [ ] **Step 2: 创建任务基类**

**文件：** `backend/jobs/tasks/base_task.py`

```python
"""任务基类，自动记录执行日志"""
import logging
from datetime import datetime
from abc import ABC, abstractmethod
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models import JobLog

logger = logging.getLogger(__name__)


class BaseTask(ABC):
    """任务基类，提供日志记录功能"""
    
    def __init__(self, name: str, job_type: str = 'cron'):
        self.name = name
        self.job_type = job_type
    
    def execute(self):
        """执行任务并记录日志"""
        db = SessionLocal()
        
        log = JobLog(
            job_name=self.name,
            job_type=self.job_type,
            start_time=datetime.now(),
            status='running'
        )
        
        try:
            # 执行具体任务
            result = self.run(db)
            
            # 记录成功
            log.end_time = datetime.now()
            log.duration = (log.end_time - log.start_time).total_seconds()
            log.status = 'success'
            log.success_count = result.get('success_count', 0)
            log.log_detail = result.get('detail', '')
            
            logger.info(f"任务 {self.name} 执行成功")
            
        except Exception as e:
            # 记录失败
            log.end_time = datetime.now()
            log.duration = (log.end_time - log.start_time).total_seconds()
            log.status = 'failed'
            log.error_message = str(e)
            log.error_count = 1
            
            logger.error(f"任务 {self.name} 执行失败: {e}")
        
        finally:
            # 保存日志
            db.add(log)
            db.commit()
            db.close()
    
    @abstractmethod
    def run(self, db: Session) -> dict:
        """具体任务逻辑，由子类实现"""
        pass
```

- [ ] **Step 3: 创建基本面数据获取任务**

**文件：** `backend/jobs/tasks/fetch_daily_basic.py`

```python
"""基本面数据获取任务"""
import logging
from datetime import datetime, date
from sqlalchemy.orm import Session
from jobs.tasks.base_task import BaseTask
from app.services.tushare import TushareService
from app.services.indicator import IndicatorService
from app.models import StockDailyBasic

logger = logging.getLogger(__name__)


class FetchDailyBasicTask(BaseTask):
    """获取每日基本面数据任务"""
    
    def __init__(self):
        super().__init__(name='fetch_daily_basic', job_type='cron')
        self.tushare_service = TushareService()
        self.indicator_service = IndicatorService()
    
    def run(self, db: Session) -> dict:
        """执行任务"""
        today = date.today()
        trade_date_str = today.strftime('%Y%m%d')
        trade_date = today.strftime('%Y-%m-%d')
        
        logger.info(f"开始获取 {trade_date} 基本面数据")
        
        # 1. 获取基本面数据
        df = self.tushare_service.get_daily_basic(trade_date_str)
        
        if df is None or df.empty:
            logger.warning(f"未获取到 {trade_date} 基本面数据")
            return {'success_count': 0, 'error_count': 0, 'detail': '数据为空'}
        
        success_count = 0
        error_count = 0
        
        # 2. 保存到数据库
        for _, row in df.iterrows():
            try:
                # 解析数据
                ts_code = row.get('ts_code', '')
                code = row.get('code', '')
                close = row.get('close')
                turnover_rate = row.get('turnover_rate')
                turnover_rate_f = row.get('turnover_rate_f')
                volume_ratio = row.get('volume_ratio')
                pe = row.get('pe')
                pe_ttm = row.get('pe_ttm')
                pb = row.get('pb')
                ps = row.get('ps')
                ps_ttm = row.get('ps_ttm')
                dv_ratio = row.get('dv_ratio')
                dv_ttm = row.get('dv_ttm')
                total_share = row.get('total_share')
                float_share = row.get('float_share')
                free_share = row.get('free_share')
                total_mv = row.get('total_mv')
                circ_mv = row.get('circ_mv')
                
                # 创建记录
                daily_basic = StockDailyBasic(
                    trade_date=trade_date,
                    ts_code=ts_code,
                    code=code,
                    close=close,
                    turnover_rate=turnover_rate,
                    turnover_rate_f=turnover_rate_f,
                    volume_ratio=volume_ratio,
                    pe=pe,
                    pe_ttm=pe_ttm,
                    pb=pb,
                    ps=ps,
                    ps_ttm=ps_ttm,
                    dv_ratio=dv_ratio,
                    dv_ttm=dv_ttm,
                    total_share=total_share,
                    float_share=float_share,
                    free_share=free_share,
                    total_mv=total_mv,
                    circ_mv=circ_mv
                )
                
                # 检查是否已存在
                existing = db.query(StockDailyBasic).filter(
                    StockDailyBasic.trade_date == trade_date,
                    StockDailyBasic.ts_code == ts_code
                ).first()
                
                if existing:
                    # 更新
                    for key in ['close', 'turnover_rate', 'turnover_rate_f', 'volume_ratio',
                                'pe', 'pe_ttm', 'pb', 'ps', 'ps_ttm', 'dv_ratio', 'dv_ttm',
                                'total_share', 'float_share', 'free_share', 'total_mv', 'circ_mv']:
                        setattr(existing, key, getattr(daily_basic, key))
                else:
                    # 新增
                    db.add(daily_basic)
                
                success_count += 1
                
            except Exception as e:
                logger.error(f"保存股票 {row.get('ts_code', '')} 数据失败: {e}")
                error_count += 1
                continue
        
        # 提交数据库
        db.commit()
        
        logger.info(f"基本面数据保存完成：成功 {success_count}，失败 {error_count}")
        
        # 3. 立即计算技术指标
        logger.info(f"开始计算技术指标")
        indicator_result = self.indicator_service.calculate_indicators(db, trade_date)
        
        # 合并结果
        total_success = success_count + indicator_result.get('success_count', 0)
        total_error = error_count + indicator_result.get('error_count', 0)
        
        return {
            'success_count': total_success,
            'error_count': total_error,
            'detail': f"基本面数据: 成功 {success_count}, 失败 {error_count}\n"
                     f"指标计算: 成功 {indicator_result.get('success_count', 0)}, "
                     f"失败 {indicator_result.get('error_count', 0)}"
        }
```

- [ ] **Step 4: 创建APScheduler配置**

**文件：** `backend/jobs/scheduler.py`

```python
"""APScheduler任务调度器配置"""
import logging
import yaml
from pathlib import Path
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from jobs.tasks.fetch_daily_basic import FetchDailyBasicTask

logger = logging.getLogger(__name__)


class JobScheduler:
    """任务调度器"""
    
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.load_config()
    
    def load_config(self):
        """加载任务配置"""
        config_file = Path(__file__).parent / 'jobs_config.yaml'
        
        with open(config_file, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
    
    def start(self):
        """启动调度器"""
        logger.info("启动任务调度器")
        
        # 添加任务
        for task_name, task_config in self.config['tasks'].items():
            if not task_config.get('enabled', False):
                logger.info(f"任务 {task_name} 未启用，跳过")
                continue
            
            # 创建任务实例
            if task_name == 'fetch_daily_basic':
                task = FetchDailyBasicTask()
            else:
                logger.warning(f"未知任务 {task_name}")
                continue
            
            # 添加到调度器
            trigger = CronTrigger.from_crontab(task_config['schedule'])
            self.scheduler.add_job(
                task.execute,
                trigger=trigger,
                name=task_name,
                id=task_name
            )
            
            logger.info(f"已添加任务 {task_name}，调度: {task_config['schedule']}")
        
        # 启动调度器
        self.scheduler.start()
        logger.info("任务调度器已启动")
    
    def stop(self):
        """停止调度器"""
        self.scheduler.shutdown()
        logger.info("任务调度器已停止")


# 全局调度器实例
scheduler = JobScheduler()
```

- [ ] **Step 5: 在main.py中启动调度器**

**文件：** `backend/app/main.py`（修改）

添加调度器启动逻辑：

```python
from jobs.scheduler import scheduler
import atexit

# 在应用启动时启动调度器
@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    # 启动任务调度器
    scheduler.start()
    
    # 注册退出清理
    atexit.register(lambda: scheduler.stop())

@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    scheduler.stop()
```

- [ ] **Step 6: 提交代码**

```bash
cd E:/everyday-stock
git add backend/jobs/ backend/app/main.py
git commit -m "feat: add job scheduler system with APScheduler"
```

---

## Task 6: 修改股票详情接口

### Step 1: 修改Schema字段名

**文件：** `backend/app/schemas/stock.py`（修改）

修改 `StockDetailData` 类，将 `history` 改为 `kline`：

```python
class KlineItem(BaseModel):
    """K线数据项"""
    date: date
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    close: Optional[float] = None
    volume: Optional[int] = None
    change_rate: Optional[float] = None
    change_amount: Optional[float] = None
    ma5: Optional[float] = None
    ma10: Optional[float] = None
    ma20: Optional[float] = None
    
    class Config:
        from_attributes = True


class StockDetailData(BaseModel):
    """股票详情数据"""
    basic: StockBasicModel
    kline: List[KlineItem]  # 修改：history → kline
    stats: StockStats
```

- [ ] **Step 2: 修改API接口逻辑**

**文件：** `backend/app/routers/stock.py`（修改）

修改 `get_stock_detail` 函数，添加均线数据：

```python
from sqlalchemy import desc, asc
from app.models import StockIndicator

@router.get("/detail/{code}/", response_model=ApiResponse)
async def get_stock_detail(
    code: str,
    days: int = Query(30, ge=1, le=365, description="历史数据天数"),
    db: Session = Depends(get_db),
):
    """获取股票详情"""
    # 获取基础信息
    basic = db.query(StockBasic).filter(StockBasic.code == code).first()
    if not basic:
        raise HTTPException(status_code=404, detail=f"股票代码 {code} 不存在")
    
    # 获取历史行情数据
    history_spots = (
        db.query(StockSpot)
        .filter(StockSpot.code == code)
        .order_by(desc(StockSpot.date))
        .limit(days)
        .all()
    )
    
    # 获取技术指标数据（均线）
    indicators = (
        db.query(StockIndicator)
        .filter(StockIndicator.code == code)
        .order_by(desc(StockIndicator.date))
        .limit(days)
        .all()
    )
    
    # 合合数据：将均线数据添加到K线数据
    kline_data = []
    indicator_dict = {ind.date: ind for ind in indicators}
    
    for spot in reversed(history_spots):
        kline_item = {
            'date': spot.date,
            'open': spot.open_price,
            'high': spot.high_price,
            'low': spot.low_price,
            'close': spot.new_price,
            'volume': spot.volume,
            'change_rate': spot.change_rate,
            'change_amount': spot.ups_downs,
        }
        
        # 添加均线数据
        if spot.date in indicator_dict:
            ind = indicator_dict[spot.date]
            kline_item['ma5'] = ind.ma5
            kline_item['ma10'] = ind.ma10
            kline_item['ma20'] = ind.ma20
        
        kline_data.append(kline_item)
    
    # 计算统计指标
    if len(history_spots) > 0:
        first = history_spots[-1]
        last = history_spots[0]
        total_change_rate = ((last.new_price - first.new_price) / first.new_price * 100) if first.new_price else 0
        max_gain = max([s.change_rate or 0 for s in history_spots])
        max_loss = min([s.change_rate or 0 for s in history_spots])
        avg_volume = sum([s.volume or 0 for s in history_spots]) / len(history_spots)
    
    stats = {
        'total_change_rate': round(total_change_rate, 2),
        'max_gain': round(max_gain, 2),
        'max_loss': round(max_loss, 2),
        'avg_volume': int(avg_volume),
    }
    
    data = {
        'basic': StockBasicModel.from_orm(basic),
        'kline': kline_data,
        'stats': stats,
    }
    
    return ApiResponse(code=0, message="success", data=data)
```

- [ ] **Step 3: 提交代码**

```bash
cd E:/everyday-stock
git add backend/app/schemas/stock.py backend/app/routers/stock.py
git commit -m "fix: modify stock detail API to return kline field with ma data"
```

---

## Task 7: 创建前端API接口

### Step 1: 修改stock API类型定义

**文件：** `frontend/src/api/stock.ts`（修改）

```typescript
export interface KlineItem {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  change_rate: number;  // 修改字段名
  change_amount: number;
  ma5?: number;   // 新增均线字段
  ma10?: number;
  ma20?: number;
}

export interface StockDetail {
  basic: {
    code: string;
    name: string;
    industry: string;
    market: string;
  };
  kline: KlineItem[];  // 修改字段名：history → kline
  stats: {
    total_change_rate: number;
    max_gain: number;
    max_loss: number;
    avg_volume: number;
  };
}
```

- [ ] **Step 2: 提交代码**

```bash
cd E:/everyday-stock
git add frontend/src/api/stock.ts
git commit -m "fix: modify frontend stock API types to match backend kline field"
```

---

## Task 8: 改造前端股票详情页

### Step 1: 修改详情页数据映射

**文件：** `frontend/src/pages/stock/detail/index.vue`（修改）

```vue
<script setup>
const fetchStockDetail = async () => {
  const code = route.params.code as string;
  if (!code) return;

  loading.value = true;
  try {
    stockDetail.value = await getStockDetail(code, days.value);
  } catch (error) {
    console.error('Failed to fetch stock detail:', error);
  } finally {
    loading.value = false;
  }
};

// 修改计算逻辑，使用后端返回的kline数据
const todayQuote = computed(() => {
  if (!stockDetail.value?.kline || stockDetail.value.kline.length === 0) return null;
  return stockDetail.value.kline[stockDetail.value.kline.length - 1];
});

const stats = computed(() => {
  return stockDetail.value?.stats || null;
});
</script>
```

- [ ] **Step 2: 改造K线图组件**

**文件：** `frontend/src/components/StockChart.vue`（修改）

```vue
<script setup>
const updateChart = () => {
  if (!chart || !props.data || props.data.length === 0) return;

  const dates = props.data.map((item) => item.date);
  const ohlc = props.data.map((item) => [item.open, item.close, item.low, item.high]);
  const volumes = props.data.map((item) => item.volume);
  
  // 使用后端计算的均线数据
  const ma5Data = props.data.map((item) => item.ma5 || '-');
  const ma10Data = props.data.map((item) => item.ma10 || '-');
  const ma20Data = props.data.map((item) => item.ma20 || '-');

  // ... 其余配置保持不变，使用后端数据
};
</script>
```

- [ ] **Step 3: 提交代码**

```bash
cd E:/everyday-stock
git add frontend/src/pages/stock/detail/index.vue frontend/src/components/StockChart.vue
git commit -m "fix: update frontend to use kline field and backend-calculated ma data"
```

---

## Task 9: 创建任务日志查询接口

### Step 1: 创建系统管理路由

**文件：** `backend/app/routers/system.py`

```python
"""系统管理相关API路由"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.database import get_db
from app.models import JobLog
from app.schemas import ApiResponse, JobLogListData, JobLogItem

router = APIRouter(prefix="/jobs", tags=["系统管理"])


@router.get("/logs/", response_model=ApiResponse)
async def get_job_logs(
    job_name: str = Query(None, description="任务名称筛选"),
    status: str = Query(None, description="状态筛选"),
    start_date: str = Query(None, description="开始日期"),
    end_date: str = Query(None, description="结束日期"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """查询任务执行日志"""
    query = db.query(JobLog)
    
    # 筛选条件
    if job_name:
        query = query.filter(JobLog.job_name == job_name)
    
    if status:
        query = query.filter(JobLog.status == status)
    
    if start_date:
        query = query.filter(JobLog.start_time >= start_date)
    
    if end_date:
        query = query.filter(JobLog.start_time <= end_date)
    
    # 排序
    query = query.order_by(desc(JobLog.start_time))
    
    # 统计总数
    total = query.count()
    
    # 分页
    logs = query.offset((page - 1) * page_size).limit(page_size).all()
    
    # 构建响应
    data = JobLogListData(
        total=total,
        page=page,
        page_size=page_size,
        logs=[JobLogItem.from_orm(log) for log in logs]
    )
    
    return ApiResponse(code=0, message="success", data=data)
```

- [ ] **Step 2: 在main.py中注册路由**

**文件：** `backend/app/main.py`（修改）

```python
from app.routers import stock, system

app.include_router(stock.router)
app.include_router(system.router)
```

- [ ] **Step 3: 提交代码**

```bash
cd E:/everyday-stock
git add backend/app/routers/system.py backend/app/main.py
git commit -m "feat: add job logs query API endpoint"
```

---

## 实施完成检查

### Step 1: 运行完整测试

启动后端服务：
```bash
cd E:/everyday-stock/backend
python -m uvicorn app.main:app --reload --port 8000
```

启动前端服务：
```bash
cd E:/everyday-stock/frontend
npm run dev
```

访问测试页面：
- 股票详情页：http://localhost:3006/stock/detail/000001
- 检查K线图是否显示均线
- 检查换手率数据是否正常（需要收盘后获取数据）

### Step 2: 验证任务调度

检查任务调度器是否启动：
```bash
# 查看后端日志
tail -f logs/app.log
```

预期看到：
```
启动任务调度器
已添加任务 fetch_daily_basic，调度: 10 15 * * 1-5
任务调度器已启动
```

---

**计划完成！接下来可以选择执行方式：**

1. **Subagent-Driven (推荐)** - 我将使用 superpowers:subagent-driven-development，为每个任务启动独立子代理，任务间进行审核，快速迭代

2. **Inline Execution** - 在当前会话中使用 superpowers:executing-plans，批量执行任务并设置检查点

**请选择执行方式。**