# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

股票数据管理系统，前后端分离架构：
- **Frontend**: Vue 3 + TDesign Vue Next + Vite + Pinia + ECharts
- **Backend**: FastAPI + SQLAlchemy + MySQL
- **Data Source**: Tushare Pro API

## Key Commands

### Quick Start (Recommended)
```bash
python start.py
```
一键启动前后端服务：
- Backend: http://127.0.0.1:8000 (API docs: /docs)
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
python -m uvicorn app.main:app --reload --port 8000
```

### Data Scripts
```bash
cd backend/scripts
python init_all.py               # 初始化所有数据
python fetch_realtime.py         # 获取当日数据
python fetch_history.py          # 获取历史数据
python fetch_basic.py            # 获取股票基础信息
```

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