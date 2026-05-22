# 前后端分离重构设计文档

**Date:** 2026-05-21

**Goal:** 将 Django Admin 前端重构为 Vue 3 + TDesign Vue 前后端分离架构，提供更好的数据展示和交互体验。

**Architecture:** 后端 Django REST Framework 提供 API，前端 Vue 3 + TDesign Vue 作为子项目独立运行，通过 Axios 调用 API。K 线图使用 ECharts 展示走势。无认证，直接访问。

**Tech Stack:**
- 后端：Django 3.2 + Django REST Framework + django-cors-headers
- 前端：Vue 3 + Vite + TDesign Vue + Pinia + Axios + ECharts
- 模板来源：E:\clean-tdesgin-vue\tdesgin-starter-full-template

---

## 一、目录结构

```
everyday-stock/
├── backend/                    # Django 后端（原项目文件移入）
│   ├── core/
│   │   ├── models.py           # 已有，不变
│   │   ├── serializers.py      # 新建：DRF 序列化器
│   │   ├── api_views.py        # 新建：API 视图（无认证）
│   │   ├── urls_api.py         # 新建：API 路由
│   │   └── admin.py            # 保留
│   ├── stock_project/
│   │   ├── settings.py         # 新增 DRF、CORS 配置
│   │   ├── urls.py             # 挂载 API 路由
│   │   └── wsgi.py
│   ├── scripts/                # 已有，不变
│   ├── config/                 # 已有，不变
│   ├── requirements.txt        # 新增 DRF、CORS 依赖
│   └── manage.py               # 路径更新
│
├── frontend/                   # Vue 前端（从模板复制）
│   ├── src/
│   │   ├── api/
│   │   │   ├── request.ts      # Axios 配置（无 Token 逻辑）
│   │   │   └── stock.ts        # 股票 API 封装
│   │   ├── pages/
│   │   │   ├── dashboard/      # 首页
│   │   │   └── stock/
│   │   │       ├── list/       # 列表页
│   │   │       └── detail/     # 详情页
│   │   ├── components/
│   │   │   ├── StockChart.vue  # K 线图组件（ECharts）
│   │   │   ├── StockFilter.vue # 筛选组件
│   │   │   └── StockTable.vue  # 可配置列表
│   │   ├── router/
│   │   │   ├── index.ts        # 主路由（无守卫）
│   │   │   └── modules/stock.ts
│   │   ├── store/stock.ts      # Pinia 状态（无 user store）
│   │   └── hooks/
│   │       ├── useStockFilter.ts
│   │       └── useTableConfig.ts
│   └── package.json, vite.config.ts, .env.development
│
└── docs/
```

**移除内容（无认证）：**
- `src/pages/login/index.vue`（登录页）
- `src/api/auth.ts`（认证 API）
- `src/store/user.ts`（用户状态）
- 路由守卫（无需 Token 验证）
- 后端 JWT 配置

---

## 二、后端 API 设计

### 2.1 API 路由

| 路由 | 方法 | 功能 |
|------|------|------|
| `/api/stock/dashboard/` | GET | 今日市场统计（上涨数、下跌数、成交额） |
| `/api/stock/list/` | GET | 股票列表（分页、筛选、排序） |
| `/api/stock/detail/{code}/` | GET | 股票详情（基础信息+行情+K线+统计） |
| `/api/stock/basic/` | GET | 股票基础信息列表（用于下拉选择） |

### 2.2 参数设计

#### `/api/stock/list/` 参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| date | string | 是 | 日期（YYYY-MM-DD） |
| page | int | 否 | 页码，默认1 |
| page_size | int | 否 | 每页条数，默认50 |
| code | string | 否 | 股票代码搜索 |
| name | string | 否 | 股票名称搜索 |
| order_by | string | 否 | 排序字段 |
| order | string | 否 | asc/desc |
| change_rate_min | float | 否 | 涨跌幅最小值 |
| change_rate_max | float | 否 | 涨跌幅最大值 |
| volume_min | float | 否 | 成交量最小值（股） |
| volume_max | float | 否 | 成交量最大值（股） |
| industry | string | 否 | 行业（多选，逗号分隔） |
| market | string | 否 | 市场类型（主板/创业板/科创板） |
| amplitude_min | float | 否 | 振幅最小值 |
| amplitude_max | float | 否 | 振幅最大值 |
| turnoverrate_min | float | 否 | 换手率最小值 |
| turnoverrate_max | float | 否 | 换手率最大值 |

#### `/api/stock/detail/{code}/` 参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| days | int | 否 | 历史天数，默认30，可选60/90 |

### 2.3 返回数据结构

#### `/api/stock/dashboard/`

```json
{
  "code": 0,
  "data": {
    "date": "2026-05-21",
    "total": 5000,
    "up_count": 2500,
    "down_count": 2000,
    "flat_count": 500,
    "total_amount": 60000000000,
    "top_gainers": [{"code": "000001", "name": "平安银行", "change_rate": 10.0}],
    "top_losers": [{"code": "000002", "name": "万科A", "change_rate": -8.5}]
  }
}
```

#### `/api/stock/list/`

```json
{
  "code": 0,
  "data": {
    "total": 5000,
    "page": 1,
    "page_size": 50,
    "list": [{
      "code": "000001", "name": "平安银行", "date": "2026-05-21",
      "new_price": 12.50, "change_rate": 2.30, "ups_downs": 0.28,
      "volume": 120000000, "deal_amount": 1500000000,
      "amplitude": 5.73, "turnoverrate": 0.80,
      "open_price": 12.20, "high_price": 12.80, "low_price": 12.10, "pre_close_price": 12.22
    }]
  }
}
```

#### `/api/stock/detail/{code}/`

```json
{
  "code": 0,
  "data": {
    "basic": {"code": "000001", "name": "平安银行", "industry": "银行", "market": "主板", "list_date": "1991-04-03", "is_hs": "是"},
    "today": {"date": "2026-05-21", "new_price": 12.50, "change_rate": 2.30, "volume": 120000000, "amount": 1500000000},
    "history": [{"date": "2026-05-20", "new_price": 12.22, "change_rate": 1.5}],
    "stats": {"total_change_rate": 15.2, "max_change_rate": 5.3, "min_change_rate": -3.2, "avg_volume": 80000000, "avg_turnoverrate": 0.65}
  }
}
```

---

## 三、前端页面设计

### 3.1 首页（Dashboard）`/dashboard`

- 统计卡片：上涨数、下跌数、平盘数、总成交额
- 涨幅榜前10、跌幅榜前10（t-table）
- 涨跌幅分布图（ECharts 柱状图）

### 3.2 股票列表页 `/stock/list`

- 筛选：日期、代码/名称、排序、行业、市场、涨跌幅范围、成交量范围、振幅范围、换手率范围
- 可配置列表格（localStorage 存储），默认列：代码、名称、最新价、涨跌幅、成交量、成交额、振幅
- 分页

### 3.3 股票详情页 `/stock/detail/:code`

- 基础信息卡片：代码、名称、行业、市场、上市日期
- 当日行情：最新价、涨跌幅、开盘/最高/最低/成交量等
- K 线走势图（ECharts candlestick，日期范围 30/60/90 天）
- 统计指标：累计涨跌幅、最大涨跌幅、平均成交量、平均换手率

---

## 四、后端改动清单

### 4.1 安装依赖

```
djangorestframework>=3.12
django-cors-headers>=3.7
```

### 4.2 settings.py 新增

```python
INSTALLED_APPS += ['rest_framework', 'corsheaders']
MIDDLEWARE.insert(0, 'corsheaders.middleware.CorsMiddleware')  # 第一个
CORS_ALLOWED_ORIGINS = ['http://localhost:3000']
REST_FRAMEWORK = {'DEFAULT_AUTHENTICATION_CLASSES': []}  # 无认证
```

### 4.3 新建文件

| 文件 | 功能 |
|------|------|
| `core/serializers.py` | StockSpotSerializer, StockBasicSerializer |
| `core/api_views.py` | DashboardView, StockListView, StockDetailView, StockBasicView |
| `core/urls_api.py` | API URL 配置 |

---

## 五、前端改动清单

### 5.1 初始化

1. 复制 `E:\clean-tdesgin-vue\tdesgin-starter-full-template` 到 `frontend/`
2. 修改 `.env.development` 配置 API 地址为 `http://localhost:8000`
3. 安装 ECharts：`npm install echarts`

### 5.2 新建文件

| 文件 | 功能 |
|------|------|
| `src/api/request.ts` | Axios 配置（无 Token） |
| `src/api/stock.ts` | 股票 API 请求 |
| `src/pages/dashboard/index.vue` | 首页 |
| `src/pages/stock/list/index.vue` | 列表页 |
| `src/pages/stock/detail/index.vue` | 详情页 |
| `src/components/StockChart.vue` | K 线图组件 |
| `src/components/StockFilter.vue` | 筛选组件 |
| `src/components/StockTable.vue` | 可配置列表 |
| `src/router/modules/stock.ts` | 股票路由 |
| `src/store/stock.ts` | 股票状态 |
| `src/hooks/useStockFilter.ts` | 筛选逻辑 |
| `src/hooks/useTableConfig.ts` | 列配置逻辑 |

### 5.3 修改文件

| 文件 | 改动 |
|------|------|
| `src/router/index.ts` | 增加股票路由 |
| `src/layouts/components/MenuContent.vue` | 菜单项：首页、股票列表 |

---

## 六、开发流程（Phase 串行）

### Phase 1: 后端迁移 + DRF API

1. 创建 backend/，移动原项目文件
2. 更新 settings.py 路径
3. 安装 DRF + CORS，配置 settings
4. 创建 serializers.py, api_views.py, urls_api.py
5. 测试 API（curl 或浏览器）

### Phase 2: 前端初始化 + API 封装

1. 复制模板到 frontend/
2. 配置 API 地址
3. 创建 request.ts, stock.ts
4. 创建 Pinia store
5. 测试 API 调用

### Phase 3: 核心页面

1. 首页 Dashboard
2. 股票列表页（筛选+表格+分页+列配置）
3. 股票详情页（K 线图+统计）

---

## 七、注意事项

1. 后端迁移后需确保 `manage.py runserver` 正常启动
2. CORS 仅允许 `http://localhost:3000`
3. K 线图数据控制在 90 天内
4. 列配置使用 localStorage 存储
5. 仅开发环境，不涉及生产部署
