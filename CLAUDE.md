# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

股票数据管理系统，前后端分离架构：
- **Frontend**: Vue 3 + TDesign Vue Next + Vite + Pinia + ECharts
- **Backend**: FastAPI + SQLAlchemy + MySQL
- **Data Source**: Tushare Pro API

## Key Commands

### First-Time Setup
```bash
# 1. 安装依赖（推荐使用国内镜像）
pip install -r backend/requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 2. 创建数据库
python -c "import pymysql; c=pymysql.connect(host='localhost',port=3306,user='root',password='root'); cu=c.cursor(); cu.execute('CREATE DATABASE IF NOT EXISTS instockdb CHARACTER SET utf8mb4'); c.close()"

# 3. 建表
cd backend && python -c "from app.database import engine; from app.models.stock import Base; Base.metadata.create_all(engine)"

# 4. 初始化数据（stock_basic 接口限频1次/小时）
python scripts/init_all.py
```

### Quick Start
```bash
python start.py
```
一键启动前后端服务：
- Backend: http://127.0.0.1:8002 (API docs: /docs)
- Frontend: http://localhost:3006

### Frontend Only
```bash
cd frontend
npm run dev          # Development
npm run build        # Production build
npm run lint:fix     # Fix lint issues
npm run stylelint:fix # Fix style issues
```

### Backend Only
```bash
cd backend
python -m uvicorn app.main:app --reload --port 8002
```

### Data Scripts
```bash
cd backend
python scripts/init_all.py               # 一键初始化所有数据
python scripts/fetch_stock_basic.py       # 获取股票基础信息（限频1次/小时）
python scripts/fetch_realtime.py          # 获取当日数据
python scripts/fetch_history.py           # 获取历史数据（默认近30天）
```

### Environment Notes
- **Python 3.14**: `talib==0.4.28` 不可用，改用 `ta-lib>=0.6`（功能兼容）
- **Python 3.14**: `setuptools>=82` 移除了 `pkg_resources`，需 `setuptools<81`（APScheduler 3.x 依赖）
- **服务端口**: `backend/app/config.py` 中 `server_port`，默认 `8002`（支持环境变量 `SERVER_PORT` 覆盖）
- **前端代理**: `frontend/vite.config.ts` 中 proxy target 默认 `http://localhost:8002`
- **数据库配置**: `backend/app/config.py` 中 `db_password`，默认 `root`
- **Tushare Token**: `backend/config/tushare_token.txt`
- **Tushare 数据单位**: `daily` 接口 `vol` 单位为手，`amount` 单位为千元；写入DB时统一转换为股（`*100`）和元（`*1000`）
- **回补日志**: `backend/data/logs/backfill.log`（10MB 轮转，保留5份）

## Architecture

### Frontend Structure
```
frontend/src/
├── api/          # API requests (axios wrapper)
├── pages/        # Page components
│   ├── stock/    # 股票数据模块
│   │   ├── list/   # 股票列表
│   │   └── detail/ # 股票详情
│   └── system/   # 系统设置模块
│   │   ├── backfill/  # 历史数据回补
│   │   └── calendar/  # 交易日历
├── router/modules/  # Route configs (stock.ts, system.ts)
├── store/modules/   # Pinia stores (stock.ts)
├── layouts/      # Layout components (side nav)
└── components/   # Shared components (StatCard, StockChart, StockFilter)
```

### Backend Structure
```
backend/
├── app/
│   ├── main.py      # FastAPI entry
│   ├── routers/     # API routes (stock.py, system.py, calendar.py)
│   ├── models/      # SQLAlchemy models (stock.py, calendar.py)
│   ├── schemas/     # Pydantic schemas
│   └── services/    # Business logic (tushare.py, backfill.py)
├── config/          # Config files (tushare_token.txt, holidays.yaml)
└── scripts/         # Data fetch scripts
```

### Key Data Flow
1. **Tushare API** → `backend/services/tushare.py` fetches data
2. **MySQL Storage** → `backend/models/stock.py` defines tables (cn_stock_spot, cn_stock_basic)
3. **FastAPI** → `backend/routers/stock.py` exposes REST APIs
4. **Frontend** → `frontend/src/api/stock.ts` calls APIs via axios

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `/api/stock/dashboard/` | Dashboard统计数据 |
| `/api/stock/list/` | 股票列表（支持筛选、排序、分页） |
| `/api/stock/detail/{code}/` | 股票详情+历史K线 |
| `/api/stock/basic/` | 股票基础信息 |
| `/api/system/backfill/` | 数据回补状态 |
| `/api/calendar/` | 交易日历 |

## Database Tables

### cn_stock_spot (股票日线数据)
- Primary key: `(date, code)`
- Key fields: date, code, new_price, change_rate, volume, deal_amount

### cn_stock_basic (股票基础信息)
- Primary key: `code`
- Key fields: code, name, industry, market, list_status

## Route Menu Configuration

Routes in `frontend/src/router/modules/*.ts`:
- `meta.title`: Menu title (zh_CN/en_US)
- `meta.icon`: Menu icon (TDesign icon component)
- `meta.orderNo`: Menu order
- `meta.hidden`: Hide from menu (for detail pages)
- `meta.hidden !== true` is used in MenuContent.vue to filter menu items

## User Preferences

- **操作栏按钮**: 使用文件按钮样式（统一风格）