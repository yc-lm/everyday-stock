# 前后端分离重构实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 Django Admin 前端重构为 Vue 3 + TDesign Vue 前后端分离架构，提供股票数据展示、筛选、K线图等功能。

**Architecture:** 后端 Django REST Framework 提供 API（无认证），前端 Vue 3 + TDesign Vue 作为子项目独立运行，通过 Axios 调用 API。K线图使用 ECharts 展示。

**Tech Stack:**
- 后端：Django 3.2 + Django REST Framework + django-cors-headers
- 前端：Vue 3 + Vite + TDesign Vue + Pinia + Axios + ECharts
- 模板来源：E:\clean-tdesgin-vue\tdesgin-starter-full-template

---

## File Structure

```
everyday-stock/
├── backend/                    # Django 后端（原项目文件移入）
│   ├── core/
│   │   ├── models.py           # 已有，不变
│   │   ├── serializers.py      # 新建：DRF 序列化器
│   │   ├── api_views.py        # 新建：API 视图
│   │   ├── urls_api.py         # 新建：API 路由
│   │   └── admin.py            # 保留
│   │   └── migrations/         # 保留
│   │   └── tushare_fetcher.py  # 保留
│   ├── stock_project/
│   │   ├── settings.py         # 新增 DRF、CORS 配置
│   │   ├── urls.py             # 挂载 API 路由
│   │   └── wsgi.py             # 保留
│   │   └── __init__.py         # 保留
│   ├── scripts/                # 已有，不变
│   ├── config/                 # 已有，不变
│   ├── docs/                   # 已有，不变
│   ├── requirements.txt        # 新增 DRF、CORS 依赖
│   └── manage.py               # 路径更新
│
├── frontend/                   # Vue 前端（从模板复制）
│   ├── src/
│   │   ├── api/
│   │   │   ├── request.ts      # Axios 配置
│   │   │   └── stock.ts        # 股票 API 封装
│   │   ├── pages/
│   │   │   ├── dashboard/
│   │   │   │   └── index.vue   # 首页
│   │   │   └── stock/
│   │   │       ├── list/
│   │   │       │   └── index.vue  # 列表页
│   │   │       └── detail/
│   │   │           └── index.vue  # 详情页
│   │   ├── components/
│   │   │   ├── StockChart.vue     # K线图组件
│   │   │   ├── StockFilter.vue    # 筛选组件
│   │   │   ├── StockTable.vue     # 可配置列表
│   │   │   └── StatCard.vue       # 统计卡片
│   │   ├── router/
│   │   │   ├── index.ts           # 主路由
│   │   │   └── modules/
│   │   │       └── stock.ts       # 股票路由模块
│   │   ├── store/
│   │   │   └── stock.ts           # Pinia 状态
│   │   ├── hooks/
│   │   │   ├── useStockFilter.ts  # 筛选逻辑
│   │   │   └── useTableConfig.ts  # 列配置逻辑
│   │   ├── layouts/               # 模板已有
│   │   └── App.vue                # 模板已有
│   │   └── main.ts                # 模板已有
│   ├── .env.development           # API 地址配置
│   ├── package.json               # 新增 echarts
│   └── vite.config.ts             # 模板已有
│
└── docs/
    └── superpowers/
        └── specs/
            └── 2026-05-21-frontend-refactor-design.md  # 已有
```

---

## Phase 1: 后端迁移 + DRF API

### Task 1: 创建 backend 目录并迁移原项目文件

**Files:**
- Create: `E:\everyday-stock\backend\` 目录
- Move: 原项目文件到 backend/

- [ ] **Step 1: 创建 backend 目录**

```bash
mkdir -p E:/everyday-stock/backend
```

- [ ] **Step 2: 移动 core 目录**

```bash
mv E:/everyday-stock/core E:/everyday-stock/backend/
```

- [ ] **Step 3: 移动 stock_project 目录**

```bash
mv E:/everyday-stock/stock_project E:/everyday-stock/backend/
```

- [ ] **Step 4: 移动 scripts、config、docs 目录**

```bash
mv E:/everyday-stock/scripts E:/everyday-stock/backend/
mv E:/everyday-stock/config E:/everyday-stock/backend/
mv E:/everyday-stock/docs E:/everyday-stock/backend/
```

- [ ] **Step 5: 移动 manage.py**

```bash
mv E:/everyday-stock/manage.py E:/everyday-stock/backend/
```

- [ ] **Step 6: 移动 requirements.txt**

```bash
mv E:/everyday-stock/requirements.txt E:/everyday-stock/backend/
```

---

### Task 2: 更新 Django 配置路径

**Files:**
- Modify: `E:\everyday-stock\backend\manage.py`
- Modify: `E:\everyday-stock\backend\stock_project\settings.py`
- Modify: `E:\everyday-stock\backend\stock_project\wsgi.py`

- [ ] **Step 1: 更新 manage.py 路径**

修改 `E:\everyday-stock\backend\manage.py` 第10行：

```python
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
```

保持不变，因为 manage.py 现在在 backend/ 目录下。

- [ ] **Step 2: 验证 manage.py 路径正确**

```bash
cd E:/everyday-stock/backend && python manage.py check
```

Expected: `System check identified no issues (0 silenced).`

---

### Task 3: 安装 DRF 和 CORS 依赖

**Files:**
- Modify: `E:\everyday-stock\backend\requirements.txt`

- [ ] **Step 1: 添加新依赖到 requirements.txt**

在 `E:\everyday-stock\backend\requirements.txt` 末尾添加：

```txt
djangorestframework>=3.12,<4.0
django-cors-headers>=3.7,<4.0
```

- [ ] **Step 2: 安装新依赖**

```bash
cd E:/everyday-stock/backend && pip install -r requirements.txt
```

Expected: Successfully installed djangorestframework django-cors-headers

---

### Task 4: 配置 settings.py

**Files:**
- Modify: `E:\everyday-stock\backend\stock_project\settings.py`

- [ ] **Step 1: 添加 DRF 和 CORS 到 INSTALLED_APPS**

在 `E:\everyday-stock\backend\stock_project\settings.py` 的 `INSTALLED_APPS` 列表末尾添加：

```python
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'core',
    'rest_framework',      # 新增
    'corsheaders',         # 新增
]
```

- [ ] **Step 2: 添加 CORS Middleware**

在 `MIDDLEWARE` 列表开头添加（必须是第一个）：

```python
MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',  # 新增，必须在第一位
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
```

- [ ] **Step 3: 添加 CORS 配置**

在文件末尾添加：

```python
# CORS 配置（允许前端访问）
CORS_ALLOWED_ORIGINS = [
    'http://localhost:3000',
    'http://127.0.0.1:3000',
]

# DRF 配置（无认证）
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.AllowAny',
    ],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
}
```

- [ ] **Step 4: 验证配置**

```bash
cd E:/everyday-stock/backend && python manage.py check
```

Expected: `System check identified no issues (0 silenced).`

---

### Task 5: 创建序列化器

**Files:**
- Create: `E:\everyday-stock\backend\core\serializers.py`

- [ ] **Step 1: 创建 serializers.py**

创建 `E:\everyday-stock\backend\core\serializers.py`：

```python
from rest_framework import serializers
from .models import StockSpot, StockBasic


class StockBasicSerializer(serializers.ModelSerializer):
    """股票基础信息序列化器"""

    class Meta:
        model = StockBasic
        fields = [
            'code', 'ts_code', 'name', 'fullname',
            'area', 'industry', 'market', 'exchange',
            'list_status', 'list_date', 'delist_date', 'is_hs'
        ]


class StockSpotSerializer(serializers.ModelSerializer):
    """股票日线数据序列化器"""

    name = serializers.CharField(source='stock_name', read_only=True)

    class Meta:
        model = StockSpot
        fields = [
            'date', 'code', 'name',
            'new_price', 'change_rate', 'ups_downs',
            'volume', 'deal_amount',
            'amplitude', 'turnoverrate',
            'open_price', 'high_price', 'low_price', 'pre_close_price'
        ]


class StockSpotListSerializer(serializers.Serializer):
    """股票列表返回结构"""

    total = serializers.IntegerField()
    page = serializers.IntegerField()
    page_size = serializers.IntegerField()
    list = StockSpotSerializer(many=True)


class DashboardSerializer(serializers.Serializer):
    """首页统计数据结构"""

    date = serializers.CharField()
    total = serializers.IntegerField()
    up_count = serializers.IntegerField()
    down_count = serializers.IntegerField()
    flat_count = serializers.IntegerField()
    total_amount = serializers.IntegerField()
    top_gainers = serializers.ListField()
    top_losers = serializers.ListField()


class StockDetailSerializer(serializers.Serializer):
    """股票详情数据结构"""

    basic = StockBasicSerializer()
    today = StockSpotSerializer()
    history = StockSpotSerializer(many=True)
    stats = serializers.DictField()
```

- [ ] **Step 2: 验证序列化器可导入**

```bash
cd E:/everyday-stock/backend && python -c "
import django
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stock_project.settings')
django.setup()
from core.serializers import StockSpotSerializer
print('Serializer imported successfully')
"
```

Expected: `Serializer imported successfully`

---

### Task 6: 创建 API 视图

**Files:**
- Create: `E:\everyday-stock\backend\core\api_views.py`

- [ ] **Step 1: 创建 api_views.py**

创建 `E:\everyday-stock\backend\core\api_views.py`：

```python
from datetime import date, timedelta
from django.db.models import Q, Avg, Max, Min, Sum, Count
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import StockSpot, StockBasic
from .serializers import (
    StockBasicSerializer, StockSpotSerializer,
    StockSpotListSerializer, DashboardSerializer
)


class DashboardView(APIView):
    """首页统计数据 API"""

    def get(self, request):
        today = date.today()

        # 获取今日数据
        spots = StockSpot.objects.filter(date=today)

        if not spots.exists():
            return Response({'code': 1, 'message': '今日数据未更新'})

        # 统计涨跌
        up_count = spots.filter(change_rate__gt=0).count()
        down_count = spots.filter(change_rate__lt=0).count()
        flat_count = spots.filter(change_rate=0).count()
        total_count = spots.count()
        total_amount = spots.aggregate(total=Sum('deal_amount'))['total'] or 0

        # 涨幅榜前10
        top_gainers = spots.order_by('-change_rate')[:10].select_related()
        top_gainers_list = [
            {
                'code': s.code,
                'name': s.stock_name,
                'change_rate': s.change_rate,
                'new_price': s.new_price
            }
            for s in top_gainers
        ]

        # 跌幅榜前10
        top_losers = spots.order_by('change_rate')[:10]
        top_losers_list = [
            {
                'code': s.code,
                'name': s.stock_name,
                'change_rate': s.change_rate,
                'new_price': s.new_price
            }
            for s in top_losers
        ]

        data = {
            'date': str(today),
            'total': total_count,
            'up_count': up_count,
            'down_count': down_count,
            'flat_count': flat_count,
            'total_amount': int(total_amount),
            'top_gainers': top_gainers_list,
            'top_losers': top_losers_list
        }

        return Response({'code': 0, 'data': data})


class StockListView(APIView):
    """股票列表 API"""

    def get(self, request):
        # 获取日期参数（必填）
        trade_date = request.query_params.get('date')
        if not trade_date:
            return Response({'code': 1, 'message': '日期参数必填'})

        try:
            trade_date = date.fromisoformat(trade_date)
        except ValueError:
            return Response({'code': 1, 'message': '日期格式错误'})

        # 基础查询
        queryset = StockSpot.objects.filter(date=trade_date)

        # 代码/名称搜索
        code = request.query_params.get('code')
        name = request.query_params.get('name')
        if code:
            queryset = queryset.filter(code__icontains=code)
        if name:
            # 通过 StockBasic 关联查询名称
            basic_codes = StockBasic.objects.filter(name__icontains=name).values_list('code', flat=True)
            queryset = queryset.filter(code__in=basic_codes)

        # 涨跌幅范围
        change_rate_min = request.query_params.get('change_rate_min')
        change_rate_max = request.query_params.get('change_rate_max')
        if change_rate_min:
            queryset = queryset.filter(change_rate__gte=float(change_rate_min))
        if change_rate_max:
            queryset = queryset.filter(change_rate__lte=float(change_rate_max))

        # 成交量范围
        volume_min = request.query_params.get('volume_min')
        volume_max = request.query_params.get('volume_max')
        if volume_min:
            queryset = queryset.filter(volume__gte=int(volume_min))
        if volume_max:
            queryset = queryset.filter(volume__lte=int(volume_max))

        # 行业筛选
        industry = request.query_params.get('industry')
        if industry:
            industries = industry.split(',')
            basic_codes = StockBasic.objects.filter(industry__in=industries).values_list('code', flat=True)
            queryset = queryset.filter(code__in=basic_codes)

        # 市场筛选
        market = request.query_params.get('market')
        if market:
            markets = market.split(',')
            basic_codes = StockBasic.objects.filter(market__in=markets).values_list('code', flat=True)
            queryset = queryset.filter(code__in=basic_codes)

        # 振幅范围
        amplitude_min = request.query_params.get('amplitude_min')
        amplitude_max = request.query_params.get('amplitude_max')
        if amplitude_min:
            queryset = queryset.filter(amplitude__gte=float(amplitude_min))
        if amplitude_max:
            queryset = queryset.filter(amplitude__lte=float(amplitude_max))

        # 换手率范围
        turnoverrate_min = request.query_params.get('turnoverrate_min')
        turnoverrate_max = request.query_params.get('turnoverrate_max')
        if turnoverrate_min:
            queryset = queryset.filter(turnoverrate__gte=float(turnoverrate_min))
        if turnoverrate_max:
            queryset = queryset.filter(turnoverrate__lte=float(turnoverrate_max))

        # 排序
        order_by = request.query_params.get('order_by', 'code')
        order = request.query_params.get('order', 'asc')
        if order == 'desc':
            order_by = f'-{order_by}'
        queryset = queryset.order_by(order_by)

        # 分页
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 50))
        start = (page - 1) * page_size
        end = start + page_size

        total = queryset.count()
        spots = queryset[start:end]

        # 序列化
        serializer = StockSpotSerializer(spots, many=True)

        data = {
            'total': total,
            'page': page,
            'page_size': page_size,
            'list': serializer.data
        }

        return Response({'code': 0, 'data': data})


class StockDetailView(APIView):
    """股票详情 API"""

    def get(self, request, code):
        # 获取基础信息
        try:
            basic = StockBasic.objects.get(code=code)
        except StockBasic.DoesNotExist:
            return Response({'code': 1, 'message': '股票不存在'})

        # 获取历史天数
        days = int(request.query_params.get('days', 30))
        end_date = date.today()
        start_date = end_date - timedelta(days=days)

        # 获取历史数据
        history = StockSpot.objects.filter(
            code=code,
            date__gte=start_date,
            date__lte=end_date
        ).order_by('date')

        # 今日数据
        today = history.filter(date=end_date).first()

        # 统计指标
        stats = {}
        if history.exists():
            agg = history.aggregate(
                avg_volume=Avg('volume'),
                avg_turnoverrate=Avg('turnoverrate'),
                max_change_rate=Max('change_rate'),
                min_change_rate=Min('change_rate')
            )
            stats = {
                'avg_volume': int(agg['avg_volume'] or 0),
                'avg_turnoverrate': round(agg['avg_turnoverrate'] or 0, 2),
                'max_change_rate': round(agg['max_change_rate'] or 0, 2),
                'min_change_rate': round(agg['min_change_rate'] or 0, 2)
            }

            # 计算累计涨跌幅
            first = history.first()
            last = history.last()
            if first and last and first.pre_close_price:
                total_change = ((last.new_price or 0) - first.pre_close_price) / first.pre_close_price * 100
                stats['total_change_rate'] = round(total_change, 2)

        data = {
            'basic': StockBasicSerializer(basic).data,
            'today': StockSpotSerializer(today).data if today else None,
            'history': StockSpotSerializer(history, many=True).data,
            'stats': stats
        }

        return Response({'code': 0, 'data': data})


class StockBasicView(APIView):
    """股票基础信息列表 API（用于下拉选择）"""

    def get(self, request):
        # 获取所有股票基础信息
        basics = StockBasic.objects.filter(list_status='L').order_by('code')

        # 可选筛选
        industry = request.query_params.get('industry')
        if industry:
            basics = basics.filter(industry=industry)

        market = request.query_params.get('market')
        if market:
            basics = basics.filter(market=market)

        serializer = StockBasicSerializer(basics, many=True)

        return Response({'code': 0, 'data': serializer.data})
```

- [ ] **Step 2: 验证视图可导入**

```bash
cd E:/everyday-stock/backend && python -c "
import django
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stock_project.settings')
django.setup()
from core.api_views import DashboardView
print('API views imported successfully')
"
```

Expected: `API views imported successfully`

---

### Task 7: 创建 API URL 配置

**Files:**
- Create: `E:\everyday-stock\backend\core\urls_api.py`
- Modify: `E:\everyday-stock\backend\stock_project\urls.py`

- [ ] **Step 1: 创建 urls_api.py**

创建 `E:\everyday-stock\backend\core\urls_api.py`：

```python
from django.urls import path
from .api_views import DashboardView, StockListView, StockDetailView, StockBasicView

urlpatterns = [
    path('dashboard/', DashboardView.as_view(), name='api_dashboard'),
    path('list/', StockListView.as_view(), name='api_stock_list'),
    path('detail/<str:code>/', StockDetailView.as_view(), name='api_stock_detail'),
    path('basic/', StockBasicView.as_view(), name='api_stock_basic'),
]
```

- [ ] **Step 2: 修改主 urls.py 挂载 API 路由**

修改 `E:\everyday-stock\backend\stock_project\urls.py`：

```python
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/stock/', include('core.urls_api')),  # 新增 API 路由
]
```

- [ ] **Step 3: 测试 API 可访问**

启动服务器：

```bash
cd E:/everyday-stock/backend && python manage.py runserver 8000
```

访问：http://localhost:8000/api/stock/basic/

Expected: 返回 JSON 数据，code: 0

---

## Phase 2: 前端初始化 + API 封装

### Task 8: 复制前端模板

**Files:**
- Copy: `E:\clean-tdesgin-vue\tdesgin-starter-full-template` to `E:\everyday-stock\frontend`

- [ ] **Step 1: 复制模板目录**

```bash
cp -r E:/clean-tdesgin-vue/tdesgin-starter-full-template E:/everyday-stock/frontend
```

- [ ] **Step 2: 删除不需要的文件**

删除登录相关文件：

```bash
rm -rf E:/everyday-stock/frontend/src/pages/login
```

- [ ] **Step 3: 验证前端可启动**

```bash
cd E:/everyday-stock/frontend && npm install
cd E:/everyday-stock/frontend && npm run dev
```

访问：http://localhost:3000

Expected: 页面正常显示

---

### Task 9: 配置 API 地址

**Files:**
- Modify: `E:\everyday-stock\frontend\.env.development`

- [ ] **Step 1: 修改 .env.development**

修改 `E:\everyday-stock\frontend\.env.development`：

```env
# API 地址
VITE_API_URL=http://localhost:8000

# 其他配置保持不变
```

---

### Task 10: 安装 ECharts

**Files:**
- Modify: `E:\everyday-stock\frontend\package.json`

- [ ] **Step 1: 安装 echarts**

```bash
cd E:/everyday-stock/frontend && npm install echarts --save
```

Expected: echarts 安装成功

---

### Task 11: 创建 Axios 配置

**Files:**
- Create: `E:\everyday-stock\frontend\src\api\request.ts`

- [ ] **Step 1: 创建 request.ts**

创建 `E:\everyday-stock\frontend\src\api\request.ts`：

```typescript
import axios from 'axios';

const request = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  timeout: 10000,
});

// 响应拦截器
request.interceptors.response.use(
  (response) => {
    const res = response.data;
    if (res.code !== 0) {
      console.error('API Error:', res.message);
      return Promise.reject(new Error(res.message || 'Error'));
    }
    return res.data;
  },
  (error) => {
    console.error('Request Error:', error.message);
    return Promise.reject(error);
  }
);

export default request;
```

---

### Task 12: 创建股票 API 封装

**Files:**
- Create: `E:\everyday-stock\frontend\src\api\stock.ts`

- [ ] **Step 1: 创建 stock.ts**

创建 `E:\everyday-stock\frontend\src\api\stock.ts`：

```typescript
import request from './request';

// 首页统计数据
export function getDashboard() {
  return request.get('/api/stock/dashboard/');
}

// 股票列表
export interface StockListParams {
  date: string;
  page?: number;
  page_size?: number;
  code?: string;
  name?: string;
  order_by?: string;
  order?: string;
  change_rate_min?: number;
  change_rate_max?: number;
  volume_min?: number;
  volume_max?: number;
  industry?: string;
  market?: string;
  amplitude_min?: number;
  amplitude_max?: number;
  turnoverrate_min?: number;
  turnoverrate_max?: number;
}

export function getStockList(params: StockListParams) {
  return request.get('/api/stock/list/', { params });
}

// 股票详情
export function getStockDetail(code: string, days?: number) {
  return request.get(`/api/stock/detail/${code}/`, {
    params: { days: days || 30 }
  });
}

// 股票基础信息列表
export function getStockBasic(params?: { industry?: string; market?: string }) {
  return request.get('/api/stock/basic/', { params });
}
```

---

### Task 13: 创建 Pinia Store

**Files:**
- Create: `E:\everyday-stock\frontend\src\store\stock.ts`

- [ ] **Step 1: 创建 stock.ts**

创建 `E:\everyday-stock\frontend\src\store\stock.ts`：

```typescript
import { defineStore } from 'pinia';
import { getDashboard, getStockList, getStockDetail, StockListParams } from '@/api/stock';

export const useStockStore = defineStore('stock', {
  state: () => ({
    dashboard: null as any,
    stockList: [] as any[],
    stockDetail: null as any,
    total: 0,
    page: 1,
    pageSize: 50,
    filters: {
      date: '',
      code: '',
      name: '',
      changeRateMin: null as number | null,
      changeRateMax: null as number | null,
      volumeMin: null as number | null,
      volumeMax: null as number | null,
      industry: '',
      market: '',
      amplitudeMin: null as number | null,
      amplitudeMax: null as number | null,
      turnoverrateMin: null as number | null,
      turnoverrateMax: null as number | null,
      orderBy: 'code',
      order: 'asc',
    },
    loading: false,
  }),

  actions: {
    async fetchDashboard() {
      this.loading = true;
      try {
        this.dashboard = await getDashboard();
      } finally {
        this.loading = false;
      }
    },

    async fetchStockList() {
      this.loading = true;
      try {
        const params: StockListParams = {
          date: this.filters.date,
          page: this.page,
          page_size: this.pageSize,
        };

        // 添加筛选条件
        if (this.filters.code) params.code = this.filters.code;
        if (this.filters.name) params.name = this.filters.name;
        if (this.filters.changeRateMin) params.change_rate_min = this.filters.changeRateMin;
        if (this.filters.changeRateMax) params.change_rate_max = this.filters.changeRateMax;
        if (this.filters.volumeMin) params.volume_min = this.filters.volumeMin;
        if (this.filters.volumeMax) params.volume_max = this.filters.volumeMax;
        if (this.filters.industry) params.industry = this.filters.industry;
        if (this.filters.market) params.market = this.filters.market;
        if (this.filters.amplitudeMin) params.amplitude_min = this.filters.amplitudeMin;
        if (this.filters.amplitudeMax) params.amplitude_max = this.filters.amplitudeMax;
        if (this.filters.turnoverrateMin) params.turnoverrate_min = this.filters.turnoverrateMin;
        if (this.filters.turnoverrateMax) params.turnoverrate_max = this.filters.turnoverrateMax;
        if (this.filters.orderBy) params.order_by = this.filters.orderBy;
        if (this.filters.order) params.order = this.filters.order;

        const result = await getStockList(params);
        this.stockList = result.list;
        this.total = result.total;
      } finally {
        this.loading = false;
      }
    },

    async fetchStockDetail(code: string, days: number = 30) {
      this.loading = true;
      try {
        this.stockDetail = await getStockDetail(code, days);
      } finally {
        this.loading = false;
      }
    },

    setFilters(filters: Partial<typeof this.filters>) {
      Object.assign(this.filters, filters);
    },

    setPage(page: number) {
      this.page = page;
    },

    setPageSize(size: number) {
      this.pageSize = size;
      this.page = 1;
    },

    resetFilters() {
      this.filters = {
        date: '',
        code: '',
        name: '',
        changeRateMin: null,
        changeRateMax: null,
        volumeMin: null,
        volumeMax: null,
        industry: '',
        market: '',
        amplitudeMin: null,
        amplitudeMax: null,
        turnoverrateMin: null,
        turnoverrateMax: null,
        orderBy: 'code',
        order: 'asc',
      };
      this.page = 1;
    },
  },
});
```

---

## Phase 3: 核心页面开发

### Task 14: 创建路由配置

**Files:**
- Create: `E:\everyday-stock\frontend\src\router\modules\stock.ts`
- Modify: `E:\everyday-stock\frontend\src\router\index.ts`

- [ ] **Step 1: 创建 stock.ts 路由模块**

创建 `E:\everyday-stock\frontend\src\router\modules\stock.ts`：

```typescript
export default [
  {
    path: '/stock',
    name: 'stock',
    component: () => import('@/layouts/index.vue'),
    children: [
      {
        path: 'list',
        name: 'stockList',
        component: () => import('@/pages/stock/list/index.vue'),
        meta: { title: '股票列表' },
      },
      {
        path: 'detail/:code',
        name: 'stockDetail',
        component: () => import('@/pages/stock/detail/index.vue'),
        meta: { title: '股票详情' },
      },
    ],
  },
];
```

- [ ] **Step 2: 修改主路由挂载模块**

修改 `E:\everyday-stock\frontend\src\router\index.ts`，添加：

```typescript
import stockRoutes from './modules/stock';

const routes = [
  // ...existing routes
  {
    path: '/dashboard',
    name: 'dashboard',
    component: () => import('@/pages/dashboard/index.vue'),
    meta: { title: '首页' },
  },
  ...stockRoutes,
];
```

---

### Task 15: 创建统计卡片组件

**Files:**
- Create: `E:\everyday-stock\frontend\src\components\StatCard.vue`

- [ ] **Step 1: 创建 StatCard.vue**

创建 `E:\everyday-stock\frontend\src\components\StatCard.vue`：

```vue
<template>
  <t-card :bordered="false" class="stat-card">
    <div class="stat-card-content">
      <div class="stat-title">{{ title }}</div>
      <div class="stat-value" :style="{ color: color }">
        {{ formattedValue }}
      </div>
      <div v-if="suffix" class="stat-suffix">{{ suffix }}</div>
    </div>
  </t-card>
</template>

<script setup lang="ts">
import { computed } from 'vue';

const props = defineProps<{
  title: string;
  value: number;
  color?: string;
  suffix?: string;
}>();

const formattedValue = computed(() => {
  if (props.value >= 100000000) {
    return (props.value / 100000000).toFixed(2);
  }
  if (props.value >= 10000) {
    return (props.value / 10000).toFixed(2);
  }
  return props.value.toString();
});
</script>

<style scoped>
.stat-card {
  margin-bottom: 16px;
}
.stat-card-content {
  text-align: center;
}
.stat-title {
  font-size: 14px;
  color: var(--td-text-color-secondary);
  margin-bottom: 8px;
}
.stat-value {
  font-size: 24px;
  font-weight: bold;
}
.stat-suffix {
  font-size: 12px;
  color: var(--td-text-color-placeholder);
  margin-top: 4px;
}
</style>
```

---

### Task 16: 创建首页 Dashboard

**Files:**
- Create: `E:\everyday-stock\frontend\src\pages\dashboard\index.vue`

- [ ] **Step 1: 创建 dashboard/index.vue**

创建 `E:\everyday-stock\frontend\src\pages\dashboard\index.vue`：

```vue
<template>
  <div class="dashboard">
    <!-- 统计卡片 -->
    <t-row :gutter="16">
      <t-col :span="3">
        <StatCard title="上涨" :value="dashboard?.up_count || 0" color="#00a870" suffix="只" />
      </t-col>
      <t-col :span="3">
        <StatCard title="下跌" :value="dashboard?.down_count || 0" color="#e34d59" suffix="只" />
      </t-col>
      <t-col :span="3">
        <StatCard title="平盘" :value="dashboard?.flat_count || 0" color="#0052d9" suffix="只" />
      </t-col>
      <t-col :span="3">
        <StatCard title="总成交额" :value="dashboard?.total_amount || 0" suffix="亿" />
      </t-col>
    </t-row>

    <!-- 涨跌榜 -->
    <t-row :gutter="16">
      <t-col :span="6">
        <t-card title="涨幅榜 TOP10" :bordered="false">
          <t-table
            :data="dashboard?.top_gainers || []"
            :columns="gainerColumns"
            row-key="code"
            size="small"
          />
        </t-card>
      </t-col>
      <t-col :span="6">
        <t-card title="跌幅榜 TOP10" :bordered="false">
          <t-table
            :data="dashboard?.top_losers || []"
            :columns="loserColumns"
            row-key="code"
            size="small"
          />
        </t-card>
      </t-col>
    </t-row>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue';
import { useStockStore } from '@/store/stock';
import StatCard from '@/components/StatCard.vue';

const stockStore = useStockStore();
const dashboard = computed(() => stockStore.dashboard);

const gainerColumns = [
  { colKey: 'code', title: '代码', width: 80 },
  { colKey: 'name', title: '名称', width: 100 },
  { colKey: 'change_rate', title: '涨跌幅', width: 80, cell: (h, { row }) => h('span', { style: { color: '#00a870' } }, `${row.change_rate}%`) },
  { colKey: 'new_price', title: '最新价', width: 80 },
];

const loserColumns = [
  { colKey: 'code', title: '代码', width: 80 },
  { colKey: 'name', title: '名称', width: 100 },
  { colKey: 'change_rate', title: '涨跌幅', width: 80, cell: (h, { row }) => h('span', { style: { color: '#e34d59' } }, `${row.change_rate}%`) },
  { colKey: 'new_price', title: '最新价', width: 80 },
];

onMounted(() => {
  stockStore.fetchDashboard();
});
</script>

<style scoped>
.dashboard {
  padding: 16px;
}
</style>
```

- [ ] **Step 2: 添加缺失的 import**

修改上述文件，添加 `computed` 导入：

```typescript
import { onMounted, computed } from 'vue';
```

---

### Task 17: 创建筛选组件

**Files:**
- Create: `E:\everyday-stock\frontend\src\components\StockFilter.vue`

- [ ] **Step 1: 创建 StockFilter.vue**

创建 `E:\everyday-stock\frontend\src\components\StockFilter.vue`：

```vue
<template>
  <div class="stock-filter">
    <!-- 常用筛选 -->
    <t-row :gutter="16" class="common-filter">
      <t-col :span="2">
        <t-date-picker
          v-model="filters.date"
          :clearable="false"
          placeholder="选择日期"
          @change="handleFilterChange"
        />
      </t-col>
      <t-col :span="2">
        <t-input
          v-model="filters.code"
          placeholder="股票代码"
          clearable
          @change="handleFilterChange"
        />
      </t-col>
      <t-col :span="2">
        <t-input
          v-model="filters.name"
          placeholder="股票名称"
          clearable
          @change="handleFilterChange"
        />
      </t-col>
      <t-col :span="2">
        <t-select
          v-model="filters.orderBy"
          placeholder="排序字段"
          :options="orderOptions"
          @change="handleFilterChange"
        />
      </t-col>
    </t-row>

    <!-- 高级筛选（折叠） -->
    <t-collapse class="advanced-filter">
      <t-collapse-panel header="高级筛选">
        <t-row :gutter="16">
          <t-col :span="3">
            <div class="filter-item">
              <label>涨跌幅范围</label>
              <t-input-group>
                <t-input v-model="filters.changeRateMin" placeholder="最小" />
                <t-input v-model="filters.changeRateMax" placeholder="最大" />
              </t-input-group>
            </div>
          </t-col>
          <t-col :span="3">
            <div class="filter-item">
              <label>成交量范围（股）</label>
              <t-input-group>
                <t-input v-model="filters.volumeMin" placeholder="最小" />
                <t-input v-model="filters.volumeMax" placeholder="最大" />
              </t-input-group>
            </div>
          </t-col>
          <t-col :span="3">
            <div class="filter-item">
              <label>行业</label>
              <t-select
                v-model="filters.industry"
                placeholder="选择行业"
                :options="industryOptions"
                multiple
                clearable
              />
            </div>
          </t-col>
          <t-col :span="3">
            <div class="filter-item">
              <label>市场</label>
              <t-select
                v-model="filters.market"
                placeholder="选择市场"
                :options="marketOptions"
                multiple
                clearable
              />
            </div>
          </t-col>
          <t-col :span="3">
            <div class="filter-item">
              <label>振幅范围</label>
              <t-input-group>
                <t-input v-model="filters.amplitudeMin" placeholder="最小" />
                <t-input v-model="filters.amplitudeMax" placeholder="最大" />
              </t-input-group>
            </div>
          </t-col>
          <t-col :span="3">
            <div class="filter-item">
              <label>换手率范围</label>
              <t-input-group>
                <t-input v-model="filters.turnoverrateMin" placeholder="最小" />
                <t-input v-model="filters.turnoverrateMax" placeholder="最大" />
              </t-input-group>
            </div>
          </t-col>
        </t-row>
        <t-button theme="primary" @click="handleApplyFilter">应用筛选</t-button>
        <t-button theme="default" @click="handleResetFilter">重置</t-button>
      </t-collapse-panel>
    </t-collapse>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { useStockStore } from '@/store/stock';
import { getStockBasic } from '@/api/stock';

const stockStore = useStockStore();

const filters = ref({
  date: new Date().toISOString().split('T')[0],
  code: '',
  name: '',
  orderBy: 'code',
  order: 'asc',
  changeRateMin: '',
  changeRateMax: '',
  volumeMin: '',
  volumeMax: '',
  industry: '',
  market: '',
  amplitudeMin: '',
  amplitudeMax: '',
  turnoverrateMin: '',
  turnoverrateMax: '',
});

const orderOptions = [
  { label: '代码', value: 'code' },
  { label: '涨跌幅', value: 'change_rate' },
  { label: '成交量', value: 'volume' },
  { label: '成交额', value: 'deal_amount' },
  { label: '振幅', value: 'amplitude' },
];

const industryOptions = ref([]);
const marketOptions = [
  { label: '主板', value: '主板' },
  { label: '创业板', value: '创业板' },
  { label: '科创板', value: '科创板' },
];

// 加载行业列表
onMounted(async () => {
  const basics = await getStockBasic();
  const industries = [...new Set(basics.map((b: any) => b.industry))];
  industryOptions.value = industries.map((i: string) => ({ label: i, value: i }));
});

const handleFilterChange = () => {
  stockStore.setFilters(filters.value);
  stockStore.fetchStockList();
};

const handleApplyFilter = () => {
  handleFilterChange();
};

const handleResetFilter = () => {
  filters.value = {
    date: new Date().toISOString().split('T')[0],
    code: '',
    name: '',
    orderBy: 'code',
    order: 'asc',
    changeRateMin: '',
    changeRateMax: '',
    volumeMin: '',
    volumeMax: '',
    industry: '',
    market: '',
    amplitudeMin: '',
    amplitudeMax: '',
    turnoverrateMin: '',
    turnoverrateMax: '',
  };
  stockStore.resetFilters();
  stockStore.fetchStockList();
};
</script>

<style scoped>
.stock-filter {
  margin-bottom: 16px;
}
.common-filter {
  margin-bottom: 16px;
}
.advanced-filter {
  margin-bottom: 16px;
}
.filter-item {
  margin-bottom: 16px;
}
.filter-item label {
  display: block;
  margin-bottom: 8px;
  font-size: 14px;
}
</style>
```

---

### Task 18: 创建股票列表页

**Files:**
- Create: `E:\everyday-stock\frontend\src\pages\stock\list\index.vue`

- [ ] **Step 1: 创建 list/index.vue**

创建 `E:\everyday-stock\frontend\src\pages\stock\list\index.vue`：

```vue
<template>
  <div class="stock-list">
    <!-- 筛选 -->
    <StockFilter />

    <!-- 列配置 -->
    <t-button theme="default" @click="showColumnConfig = true" class="column-config-btn">
      列配置
    </t-button>

    <!-- 列配置弹窗 -->
    <t-dialog
      v-model:visible="showColumnConfig"
      header="列配置"
      :on-confirm="handleColumnConfigConfirm"
    >
      <t-checkbox-group v-model="selectedColumns">
        <t-checkbox value="code">代码</t-checkbox>
        <t-checkbox value="name">名称</t-checkbox>
        <t-checkbox value="new_price">最新价</t-checkbox>
        <t-checkbox value="change_rate">涨跌幅</t-checkbox>
        <t-checkbox value="ups_downs">涨跌额</t-checkbox>
        <t-checkbox value="volume">成交量</t-checkbox>
        <t-checkbox value="deal_amount">成交额</t-checkbox>
        <t-checkbox value="amplitude">振幅</t-checkbox>
        <t-checkbox value="turnoverrate">换手率</t-checkbox>
        <t-checkbox value="open_price">开盘价</t-checkbox>
        <t-checkbox value="high_price">最高价</t-checkbox>
        <t-checkbox value="low_price">最低价</t-checkbox>
        <t-checkbox value="pre_close_price">昨收价</t-checkbox>
      </t-checkbox-group>
    </t-dialog>

    <!-- 表格 -->
    <t-table
      :data="stockStore.stockList"
      :columns="columns"
      :loading="stockStore.loading"
      row-key="code"
      hover
      @row-click="handleRowClick"
    />

    <!-- 分页 -->
    <t-pagination
      v-model="stockStore.page"
      v-model:page-size="stockStore.pageSize"
      :total="stockStore.total"
      show-page-number
      show-page-size
      @change="stockStore.fetchStockList"
      @page-size-change="stockStore.fetchStockList"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { useStockStore } from '@/store/stock';
import StockFilter from '@/components/StockFilter.vue';

const router = useRouter();
const stockStore = useStockStore();

const showColumnConfig = ref(false);
const selectedColumns = ref([
  'code', 'name', 'new_price', 'change_rate', 'volume', 'deal_amount', 'amplitude'
]);

// 从 localStorage 加载列配置
onMounted(() => {
  const saved = localStorage.getItem('stockListColumns');
  if (saved) {
    selectedColumns.value = JSON.parse(saved);
  }
  stockStore.filters.date = new Date().toISOString().split('T')[0];
  stockStore.fetchStockList();
});

const columns = computed(() => {
  const allColumns = [
    { colKey: 'code', title: '代码', width: 80, fixed: 'left' },
    { colKey: 'name', title: '名称', width: 100 },
    { colKey: 'new_price', title: '最新价', width: 80 },
    {
      colKey: 'change_rate',
      title: '涨跌幅',
      width: 100,
      cell: (h: any, { row }: any) => {
        const color = row.change_rate > 0 ? '#00a870' : row.change_rate < 0 ? '#e34d59' : '#0052d9';
        return h('span', { style: { color } }, `${row.change_rate || 0}%`);
      },
    },
    { colKey: 'ups_downs', title: '涨跌额', width: 80 },
    { colKey: 'volume', title: '成交量', width: 100, cell: (h: any, { row }: any) => formatVolume(row.volume) },
    { colKey: 'deal_amount', title: '成交额', width: 100, cell: (h: any, { row }: any) => formatAmount(row.deal_amount) },
    { colKey: 'amplitude', title: '振幅', width: 80, cell: (h: any, { row }: any) => `${row.amplitude || 0}%` },
    { colKey: 'turnoverrate', title: '换手率', width: 80, cell: (h: any, { row }: any) => `${row.turnoverrate || 0}%` },
    { colKey: 'open_price', title: '开盘价', width: 80 },
    { colKey: 'high_price', title: '最高价', width: 80 },
    { colKey: 'low_price', title: '最低价', width: 80 },
    { colKey: 'pre_close_price', title: '昨收价', width: 80 },
  ];

  return allColumns.filter((col) => selectedColumns.value.includes(col.colKey));
});

const formatVolume = (volume: number) => {
  if (!volume) return '-';
  if (volume >= 100000000) return `${(volume / 100000000).toFixed(2)}亿`;
  if (volume >= 10000) return `${(volume / 10000).toFixed(2)}万`;
  return volume.toString();
};

const formatAmount = (amount: number) => {
  if (!amount) return '-';
  if (amount >= 100000000) return `${(amount / 100000000).toFixed(2)}亿`;
  if (amount >= 10000) return `${(amount / 10000).toFixed(2)}万`;
  return amount.toString();
};

const handleRowClick = ({ row }: any) => {
  router.push(`/stock/detail/${row.code}`);
};

const handleColumnConfigConfirm = () => {
  localStorage.setItem('stockListColumns', JSON.stringify(selectedColumns.value));
  showColumnConfig.value = false;
};
</script>

<style scoped>
.stock-list {
  padding: 16px;
}
.column-config-btn {
  margin-bottom: 16px;
}
</style>
```

---

### Task 19: 创建 K 线图组件

**Files:**
- Create: `E:\everyday-stock\frontend\src\components\StockChart.vue`

- [ ] **Step 1: 创建 StockChart.vue**

创建 `E:\everyday-stock\frontend\src\components\StockChart.vue`：

```vue
<template>
  <div class="stock-chart">
    <div ref="chartRef" class="chart-container"></div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch } from 'vue';
import * as echarts from 'echarts';

const props = defineProps<{
  data: Array<{ date: string; open_price: number; high_price: number; low_price: number; new_price: number; volume: number }>;
}>();

const chartRef = ref<HTMLElement>();
let chart: echarts.ECharts | null = null;

const initChart = () => {
  if (!chartRef.value) return;

  chart = echarts.init(chartRef.value);

  const dates = props.data.map((d) => d.date);
  const klineData = props.data.map((d) => [
    d.open_price || 0,
    d.new_price || 0,
    d.low_price || 0,
    d.high_price || 0,
  ]);
  const volumes = props.data.map((d) => d.volume || 0);

  const option = {
    title: {
      text: 'K线走势图',
      left: 'center',
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross',
      },
    },
    legend: {
      data: ['K线', '成交量'],
      bottom: 10,
    },
    grid: [
      {
        left: '10%',
        right: '8%',
        height: '50%',
      },
      {
        left: '10%',
        right: '8%',
        top: '65%',
        height: '20%',
      },
    ],
    xAxis: [
      {
        type: 'category',
        data: dates,
        boundaryGap: false,
        axisLine: { onZero: false },
      },
      {
        type: 'category',
        gridIndex: 1,
        data: dates,
        boundaryGap: false,
        axisLine: { onZero: false },
        axisLabel: { show: false },
      },
    ],
    yAxis: [
      {
        scale: true,
      },
      {
        scale: true,
        gridIndex: 1,
        splitNumber: 2,
        axisLabel: { show: false },
        axisLine: { show: false },
        axisTick: { show: false },
        splitLine: { show: false },
      },
    ],
    series: [
      {
        name: 'K线',
        type: 'candlestick',
        data: klineData,
        itemStyle: {
          color: '#00a870',
          color0: '#e34d59',
          borderColor: '#00a870',
          borderColor0: '#e34d59',
        },
      },
      {
        name: '成交量',
        type: 'bar',
        xAxisIndex: 1,
        yAxisIndex: 1,
        data: volumes,
        itemStyle: {
          color: (params: any) => {
            const kline = klineData[params.dataIndex];
            return kline[1] >= kline[0] ? '#00a870' : '#e34d59';
          },
        },
      },
    ],
  };

  chart.setOption(option);
};

onMounted(() => {
  initChart();
});

watch(() => props.data, () => {
  initChart();
});

onUnmounted(() => {
  chart?.dispose();
});
</script>

<style scoped>
.stock-chart {
  width: 100%;
  height: 400px;
}
.chart-container {
  width: 100%;
  height: 100%;
}
</style>
```

---

### Task 20: 创建股票详情页

**Files:**
- Create: `E:\everyday-stock\frontend\src\pages\stock\detail\index.vue`

- [ ] **Step 1: 创建 detail/index.vue**

创建 `E:\everyday-stock\frontend\src\pages\stock\detail\index.vue`：

```vue
<template>
  <div class="stock-detail">
    <!-- 返回按钮 -->
    <t-button theme="default" @click="router.back()" class="back-btn">
      返回列表
    </t-button>

    <!-- 基础信息卡片 -->
    <t-card title="基础信息" :bordered="false" class="info-card">
      <t-descriptions :column="3">
        <t-descriptions-item label="代码">{{ detail?.basic?.code }}</t-descriptions-item>
        <t-descriptions-item label="名称">{{ detail?.basic?.name }}</t-descriptions-item>
        <t-descriptions-item label="行业">{{ detail?.basic?.industry }}</t-descriptions-item>
        <t-descriptions-item label="市场">{{ detail?.basic?.market }}</t-descriptions-item>
        <t-descriptions-item label="上市日期">{{ detail?.basic?.list_date }}</t-descriptions-item>
        <t-descriptions-item label="沪深港通">{{ detail?.basic?.is_hs }}</t-descriptions-item>
      </t-descriptions>
    </t-card>

    <!-- 当日行情卡片 -->
    <t-card title="当日行情" :bordered="false" class="info-card">
      <t-row :gutter="16">
        <t-col :span="3">
          <t-statistic title="最新价" :value="detail?.today?.new_price || 0" />
        </t-col>
        <t-col :span="3">
          <t-statistic
            title="涨跌幅"
            :value="detail?.today?.change_rate || 0"
            :trend="detail?.today?.change_rate > 0 ? 'increase' : 'decrease'"
            suffix="%"
          />
        </t-col>
        <t-col :span="3">
          <t-statistic title="成交量" :value="formatVolume(detail?.today?.volume)" />
        </t-col>
        <t-col :span="3">
          <t-statistic title="成交额" :value="formatAmount(detail?.today?.deal_amount)" />
        </t-col>
      </t-row>
      <t-descriptions :column="4" class="price-info">
        <t-descriptions-item label="开盘价">{{ detail?.today?.open_price }}</t-descriptions-item>
        <t-descriptions-item label="最高价">{{ detail?.today?.high_price }}</t-descriptions-item>
        <t-descriptions-item label="最低价">{{ detail?.today?.low_price }}</t-descriptions-item>
        <t-descriptions-item label="昨收价">{{ detail?.today?.pre_close_price }}</t-descriptions-item>
        <t-descriptions-item label="振幅">{{ detail?.today?.amplitude }}%</t-descriptions-item>
        <t-descriptions-item label="换手率">{{ detail?.today?.turnoverrate }}%</t-descriptions-item>
      </t-descriptions>
    </t-card>

    <!-- 日期范围切换 -->
    <t-radio-group v-model="days" @change="handleDaysChange" class="days-selector">
      <t-radio-button :value="30">近30天</t-radio-button>
      <t-radio-button :value="60">近60天</t-radio-button>
      <t-radio-button :value="90">近90天</t-radio-button>
    </t-radio-group>

    <!-- K线图 -->
    <t-card title="走势图" :bordered="false" class="chart-card">
      <StockChart :data="detail?.history || []" />
    </t-card>

    <!-- 统计指标 -->
    <t-card title="统计指标" :bordered="false" class="stats-card">
      <t-row :gutter="16">
        <t-col :span="3">
          <t-statistic title="累计涨跌幅" :value="detail?.stats?.total_change_rate || 0" suffix="%" />
        </t-col>
        <t-col :span="3">
          <t-statistic title="最大涨幅" :value="detail?.stats?.max_change_rate || 0" suffix="%" color="success" />
        </t-col>
        <t-col :span="3">
          <t-statistic title="最大跌幅" :value="detail?.stats?.min_change_rate || 0" suffix="%" color="error" />
        </t-col>
        <t-col :span="3">
          <t-statistic title="平均成交量" :value="formatVolume(detail?.stats?.avg_volume)" />
        </t-col>
      </t-row>
    </t-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import { useStockStore } from '@/store/stock';
import StockChart from '@/components/StockChart.vue';

const router = useRouter();
const route = useRoute();
const stockStore = useStockStore();

const days = ref(30);
const code = route.params.code as string;

const detail = computed(() => stockStore.stockDetail);

onMounted(() => {
  stockStore.fetchStockDetail(code, days.value);
});

const handleDaysChange = () => {
  stockStore.fetchStockDetail(code, days.value);
};

const formatVolume = (volume: number) => {
  if (!volume) return '-';
  if (volume >= 100000000) return `${(volume / 100000000).toFixed(2)}亿`;
  if (volume >= 10000) return `${(volume / 10000).toFixed(2)}万`;
  return volume.toString();
};

const formatAmount = (amount: number) => {
  if (!amount) return '-';
  if (amount >= 100000000) return `${(amount / 100000000).toFixed(2)}亿`;
  if (amount >= 10000) return `${(amount / 10000).toFixed(2)}万`;
  return amount.toString();
};
</script>

<style scoped>
.stock-detail {
  padding: 16px;
}
.back-btn {
  margin-bottom: 16px;
}
.info-card,
.chart-card,
.stats-card {
  margin-bottom: 16px;
}
.days-selector {
  margin-bottom: 16px;
}
.price-info {
  margin-top: 16px;
}
</style>
```

---

### Task 21: 修改菜单配置

**Files:**
- Modify: `E:\everyday-stock\frontend\src\layouts\components\MenuContent.vue`

- [ ] **Step 1: 查看模板菜单结构**

查看 `E:\everyday-stock\frontend\src\layouts\components\MenuContent.vue`，找到菜单配置位置。

- [ ] **Step 2: 添加股票菜单项**

在菜单配置中添加：

```typescript
const menuList = [
  {
    name: 'dashboard',
    title: '首页',
    icon: 'dashboard',
    path: '/dashboard',
  },
  {
    name: 'stock',
    title: '股票数据',
    icon: 'chart',
    children: [
      {
        name: 'stockList',
        title: '股票列表',
        path: '/stock/list',
      },
    ],
  },
];
```

---

## Self-Review Checklist

**1. Spec coverage:**
- ✅ 后端 API（dashboard、list、detail、basic） - Task 5-7
- ✅ 前端页面（dashboard、list、detail） - Task 16、18、20
- ✅ 筛选功能（常用+高级） - Task 17
- ✅ 列配置功能 - Task 18
- ✅ K线图 - Task 19
- ✅ 无认证 - 已移除登录相关代码

**2. Placeholder scan:**
- ✅ 无 TBD、TODO
- ✅ 所有代码完整
- ✅ 所有命令明确

**3. Type consistency:**
- ✅ API 参数与前端调用一致
- ✅ 数据结构与序列化器一致
- ✅ 组件属性名称一致

---

## 完成后验证

1. **后端 API 测试：**
```bash
curl http://localhost:8000/api/stock/dashboard/
curl http://localhost:8000/api/stock/list/?date=2026-05-21
curl http://localhost:8000/api/stock/detail/000001/
```

2. **前端启动：**
```bash
cd E:/everyday-stock/frontend && npm run dev
```

访问 http://localhost:3000 验证：
- 首页统计数据显示
- 股票列表筛选、分页、列配置正常
- 股票详情 K 线图、统计指标显示