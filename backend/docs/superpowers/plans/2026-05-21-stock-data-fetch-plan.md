# 股票基础数据获取系统实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建股票数据获取系统，从Tushare获取A股日线数据存入MySQL，通过Django Admin展示。

**Architecture:** Django项目 + 核心数据App（models/admin/fetcher） + 定时脚本（history/realtime/basic）。数据单表存储于cn_stock_spot，兼容my-stock项目结构。

**Tech Stack:** Django 4.x, Tushare Pro API, MySQL, Pandas, PyMySQL

---

## 文件结构

```
everyday-stock/
├── config/
│   └── tushare_token.txt       # Tushare Token配置
├── stock_project/              # Django项目配置包
│   ├── __init__.py
│   ├── settings.py             # Django配置
│   ├── urls.py                 # URL路由
│   └── wsgi.py                 # WSGI入口
├── core/                       # 核心数据App
│   ├── __init__.py
│   ├── apps.py                 # App配置
│   ├── models.py               # StockSpot模型
│   ├── admin.py                # Django Admin配置
│   ├── tushare_fetcher.py      # Tushare API封装类
│   └── tests.py                # 单元测试
│   └── migrations/
│       └── __init__.py
├── scripts/                    # 定时脚本
│   ├── __init__.py
│   ├── fetch_history.py        # 历史数据回补
│   ├── fetch_realtime.py       # 当日数据更新
│   └── fetch_basic.py          # 股票基础信息
├── manage.py                   # Django管理脚本
└── requirements.txt            # Python依赖
```

---

## Task 1: 项目初始化与依赖配置

**Files:**
- Create: `requirements.txt`
- Create: `config/tushare_token.txt`
- Create: `manage.py`
- Create: `stock_project/__init__.py`
- Create: `stock_project/settings.py`
- Create: `stock_project/urls.py`
- Create: `stock_project/wsgi.py`

- [ ] **Step 1: 创建 requirements.txt**

```txt
django>=4.0
tushare
pandas
pymysql
sqlalchemy
```

- [ ] **Step 2: 创建 config 目录和 tushare_token.txt**

```bash
mkdir -p config
```

```txt
360924f1ea662778562d97f15b062ee61e60e6b253e5605fe35d1dd5
```

- [ ] **Step 3: 创建 Django 项目配置包**

```bash
mkdir -p stock_project
```

创建 `stock_project/__init__.py`（空文件）

- [ ] **Step 4: 创建 stock_project/settings.py**

```python
"""
Django settings for stock_project project.
"""

from pathlib import Path
import os

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-stock-data-dev-key-change-in-production'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = ['*']

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'core',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'stock_project.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'stock_project.wsgi.application'

# Database - MySQL配置
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'instockdb',
        'USER': 'root',
        'PASSWORD': 'root',
        'HOST': 'localhost',
        'PORT': 3306,
        'OPTIONS': {
            'charset': 'utf8mb4',
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
        },
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'zh-hans'
TIME_ZONE = 'Asia/Shanghai'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = 'static/'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Tushare配置
TUSHARE_TOKEN_FILE = BASE_DIR / 'config' / 'tushare_token.txt'
```

- [ ] **Step 5: 创建 stock_project/urls.py**

```python
"""
URL configuration for stock_project project.
"""
from django.contrib import admin
from django.urls import path

urlpatterns = [
    path('admin/', admin.site.urls),
]
```

- [ ] **Step 6: 创建 stock_project/wsgi.py**

```python
"""
WSGI config for stock_project project.
"""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stock_project.settings')

application = get_wsgi_application()
```

- [ ] **Step 7: 创建 manage.py**

```python
#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stock_project.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
```

- [ ] **Step 8: 验证 Django 项目初始化**

```bash
cd E:/everyday-stock && python manage.py check
```

Expected: `System check identified no issues (0 silenced).`

- [ ] **Step 9: Commit**

```bash
git add requirements.txt config/ stock_project/ manage.py
git commit -m "feat: 初始化Django项目结构和配置"
```

---

## Task 2: 创建 Core App 和数据模型

**Files:**
- Create: `core/__init__.py`
- Create: `core/apps.py`
- Create: `core/models.py`
- Create: `core/migrations/__init__.py`

- [ ] **Step 1: 创建 core 目录结构**

```bash
mkdir -p core/migrations
```

- [ ] **Step 2: 创建 core/__init__.py**

```python
# core app
```

- [ ] **Step 3: 创建 core/apps.py**

```python
from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'
    verbose_name = '核心数据'
```

- [ ] **Step 4: 创建 core/migrations/__init__.py**

（空文件）

- [ ] **Step 5: 创建 core/models.py - StockSpot 模型**

```python
from django.db import models


class StockSpot(models.Model):
    """
    股票日线数据模型
    兼容 my-stock 项目的 cn_stock_spot 表结构
    """
    date = models.DateField(verbose_name='日期', help_text='交易日期')
    code = models.CharField(max_length=6, verbose_name='代码', help_text='股票代码')
    name = models.CharField(max_length=20, verbose_name='名称', help_text='股票名称', null=True, blank=True)
    new_price = models.FloatField(verbose_name='最新价', null=True, blank=True, help_text='收盘价')
    change_rate = models.FloatField(verbose_name='涨跌幅', null=True, blank=True, help_text='涨跌幅百分比')
    ups_downs = models.FloatField(verbose_name='涨跌额', null=True, blank=True, help_text='涨跌金额')
    volume = models.BigIntegerField(verbose_name='成交量', null=True, blank=True, help_text='成交量(股)')
    deal_amount = models.BigIntegerField(verbose_name='成交额', null=True, blank=True, help_text='成交额(元)')
    amplitude = models.FloatField(verbose_name='振幅', null=True, blank=True, help_text='振幅百分比')
    turnoverrate = models.FloatField(verbose_name='换手率', null=True, blank=True, help_text='换手率百分比')
    open_price = models.FloatField(verbose_name='开盘价', null=True, blank=True)
    high_price = models.FloatField(verbose_name='最高价', null=True, blank=True)
    low_price = models.FloatField(verbose_name='最低价', null=True, blank=True)
    pre_close_price = models.FloatField(verbose_name='昨收价', null=True, blank=True)

    class Meta:
        db_table = 'cn_stock_spot'
        verbose_name = '每日股票数据'
        verbose_name_plural = '股票基本数据'
        unique_together = ['date', 'code']
        ordering = ['-date', 'code']
        indexes = [
            models.Index(fields=['code', 'date'], name='idx_code_date'),
        ]

    def __str__(self):
        return f"{self.code} {self.name} {self.date}"
```

- [ ] **Step 6: 运行 Django check 验证模型**

```bash
cd E:/everyday-stock && python manage.py check
```

Expected: `System check identified no issues (0 silenced).`

- [ ] **Step 7: 生成数据库迁移文件**

```bash
cd E:/everyday-stock && python manage.py makemigrations core
```

Expected: `Migrations for 'core': core/migrations/0001_initial.py ...`

- [ ] **Step 8: 执行数据库迁移（创建表）**

```bash
cd E:/everyday-stock && python manage.py migrate
```

Expected: `Running migrations: ... Applying core.0001_initial... OK`

- [ ] **Step 9: 验证表结构**

```bash
mysql -u root -proot -e "DESC instockdb.cn_stock_spot;"
```

Expected: 显示表结构，包含 date, code, name 等字段

- [ ] **Step 10: Commit**

```bash
git add core/
git commit -m "feat: 创建Core App和StockSpot数据模型"
```

---

## Task 3: 实现 TushareFetcher 数据获取类

**Files:**
- Create: `core/tushare_fetcher.py`
- Create: `core/tests.py`

- [ ] **Step 1: 创建测试文件 core/tests.py**

```python
import os
import unittest
from pathlib import Path
from django.test import TestCase
from django.conf import settings


class TushareFetcherTestCase(TestCase):
    """TushareFetcher 单元测试"""
    
    def setUp(self):
        # 加载 Token
        token_file = settings.BASE_DIR / 'config' / 'tushare_token.txt'
        if token_file.exists():
            self.token = token_file.read_text().strip()
        else:
            self.token = os.environ.get('TUSHARE_TOKEN', '')
    
    def test_token_loaded(self):
        """测试 Token 是否已加载"""
        self.assertTrue(len(self.token) > 0, "Tushare Token 未配置")
    
    def test_fetcher_init(self):
        """测试 TushareFetcher 初始化"""
        from core.tushare_fetcher import TushareFetcher
        fetcher = TushareFetcher(self.token)
        self.assertIsNotNone(fetcher.pro)
    
    def test_get_stock_basic(self):
        """测试获取股票基础列表"""
        from core.tushare_fetcher import TushareFetcher
        fetcher = TushareFetcher(self.token)
        df = fetcher.get_stock_basic()
        self.assertFalse(df.empty, "股票基础列表为空")
        self.assertIn('code', df.columns)
        self.assertIn('name', df.columns)
    
    def test_get_trade_calendar(self):
        """测试获取交易日历"""
        from core.tushare_fetcher import TushareFetcher
        fetcher = TushareFetcher(self.token)
        dates = fetcher.get_trade_calendar('20260101', '20260521')
        self.assertTrue(len(dates) > 0, "交易日历为空")
```

- [ ] **Step 2: 运行测试验证失败（TushareFetcher未实现）**

```bash
cd E:/everyday-stock && python manage.py test core.tests.TushareFetcherTestCase.test_fetcher_init -v 2
```

Expected: FAIL - `ImportError: cannot import name 'TushareFetcher'`

- [ ] **Step 3: 创建 core/tushare_fetcher.py - 初始化方法**

```python
import time
import logging
import pandas as pd
import tushare as ts
from typing import Set, Optional
from pathlib import Path


class TushareFetcher:
    """Tushare Pro API 数据获取封装类"""
    
    # rt_k 分批配置（按市场分批获取）
    RT_K_BATCHES = [
        '6*.SH',      # 上证主板
        '3*.SZ',      # 创业板
        '0*.SZ',      # 深证主板
        '688*.SH',    # 科创板
        '9*.BJ',      # 北交所
    ]
    
    def __init__(self, token: str, call_interval: float = 0.2):
        """
        初始化 Tushare 数据获取器
        
        :param token: Tushare API Token
        :param call_interval: API调用间隔秒数，默认0.2秒（500次/分钟限制）
        """
        self.pro = ts.pro_api(token)
        self.call_interval = call_interval
        self._last_call_time = 0.0
        self._stock_basic_cache: Optional[pd.DataFrame] = None
    
    def _apply_rate_limit(self):
        """限流控制：每次API调用间隔"""
        elapsed = time.time() - self._last_call_time
        if elapsed < self.call_interval:
            time.sleep(self.call_interval - elapsed)
        self._last_call_time = time.time()
    
    def _strip_ts_code(self, ts_code: str) -> str:
        """
        去掉 Tushare 代码后缀
        
        :param ts_code: 如 000001.SZ
        :return: 如 000001
        """
        return ts_code.split('.')[0]
    
    def _format_date(self, date_str: str) -> str:
        """
        格式化日期：YYYYMMDD → YYYY-MM-DD
        
        :param date_str: YYYYMMDD格式
        :return: YYYY-MM-DD格式
        """
        if len(date_str) == 8:
            return f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
        return date_str
```

- [ ] **Step 4: 运行测试验证初始化方法**

```bash
cd E:/everyday-stock && python manage.py test core.tests.TushareFetcherTestCase.test_fetcher_init -v 2
```

Expected: PASS

- [ ] **Step 5: 添加 get_stock_basic 方法**

```python
    def get_stock_basic(self, use_cache: bool = True) -> pd.DataFrame:
        """
        获取股票基础列表
        
        :param use_cache: 是否使用内存缓存
        :return: DataFrame，字段：code, name, industry, list_date, market
        """
        if use_cache and self._stock_basic_cache is not None:
            return self._stock_basic_cache
        
        try:
            self._apply_rate_limit()
            df = self.pro.stock_basic(
                exchange='',
                list_status='L',
                fields='ts_code,symbol,name,area,industry,market,list_date'
            )
            
            if df.empty:
                logging.warning("股票基础列表数据为空")
                return pd.DataFrame(columns=['code', 'name', 'industry', 'market', 'list_date'])
            
            # 字段处理
            df['code'] = df['ts_code'].apply(self._strip_ts_code)
            
            # 缓存到内存
            if use_cache:
                self._stock_basic_cache = df
            
            return df
        
        except Exception as e:
            logging.error(f"获取股票基础列表失败: {e}")
            return pd.DataFrame(columns=['code', 'name', 'industry', 'market', 'list_date'])
```

- [ ] **Step 6: 运行测试验证 get_stock_basic**

```bash
cd E:/everyday-stock && python manage.py test core.tests.TushareFetcherTestCase.test_get_stock_basic -v 2
```

Expected: PASS

- [ ] **Step 7: 添加 get_trade_calendar 方法**

```python
    def get_trade_calendar(self, start_date: str, end_date: str) -> Set[str]:
        """
        获取交易日历
        
        :param start_date: 开始日期 YYYYMMDD
        :param end_date: 结束日期 YYYYMMDD
        :return: 交易日集合，格式 YYYY-MM-DD
        """
        try:
            self._apply_rate_limit()
            df = self.pro.trade_cal(
                exchange='SSE',
                start_date=start_date,
                end_date=end_date,
                is_open='1'
            )
            
            if df.empty:
                logging.warning(f"交易日历数据为空: {start_date} - {end_date}")
                return set()
            
            # 转换日期格式
            trade_dates = set()
            for date_str in df['cal_date'].tolist():
                trade_dates.add(self._format_date(str(date_str)))
            
            return trade_dates
        
        except Exception as e:
            logging.error(f"获取交易日历失败: {e}")
            return set()
```

- [ ] **Step 8: 运行测试验证 get_trade_calendar**

```bash
cd E:/everyday-stock && python manage.py test core.tests.TushareFetcherTestCase.test_get_trade_calendar -v 2
```

Expected: PASS

- [ ] **Step 9: 添加 get_realtime_quote 方法**

```python
    def get_realtime_quote(self) -> pd.DataFrame:
        """
        获取全市场实时行情（使用 rt_k 接口分批获取）
        
        :return: DataFrame，字段：code, name, close, pct_chg, vol, amount 等
        """
        dfs = []
        
        for batch in self.RT_K_BATCHES:
            try:
                self._apply_rate_limit()
                df = self.pro.rt_k(ts_code=batch)
                
                if not df.empty:
                    dfs.append(df)
            
            except Exception as e:
                logging.warning(f"获取实时行情批次 {batch} 失败: {e}")
                continue
        
        if not dfs:
            logging.error("所有实时行情批次获取失败")
            return pd.DataFrame()
        
        # 合并所有批次
        result = pd.concat(dfs, ignore_index=True)
        
        # 字段处理
        result['code'] = result['ts_code'].apply(self._strip_ts_code)
        
        return result
```

- [ ] **Step 10: 添加 get_daily_quote 方法**

```python
    def get_daily_quote(self, trade_date: str) -> pd.DataFrame:
        """
        获取指定日期的日线数据
        
        :param trade_date: 交易日期 YYYYMMDD
        :return: DataFrame，字段：code, date, open, close, high, low, vol, amount 等
        """
        try:
            self._apply_rate_limit()
            df = self.pro.daily(trade_date=trade_date)
            
            if df.empty:
                return pd.DataFrame()
            
            # 字段处理
            df['code'] = df['ts_code'].apply(self._strip_ts_code)
            df['date'] = df['trade_date'].apply(self._format_date)
            
            # 单位转换：vol(手) → 股(×100)，amount(千元) → 元(×1000)
            df['vol'] = df['vol'] * 100
            df['amount'] = df['amount'] * 1000
            
            return df
        
        except Exception as e:
            logging.error(f"获取日线数据 {trade_date} 失败: {e}")
            return pd.DataFrame()
```

- [ ] **Step 11: 运行所有 TushareFetcher 测试**

```bash
cd E:/everyday-stock && python manage.py test core.tests.TushareFetcherTestCase -v 2
```

Expected: 所有测试 PASS

- [ ] **Step 12: Commit**

```bash
git add core/tushare_fetcher.py core/tests.py
git commit -m "feat: 实现TushareFetcher数据获取类"
```

---

## Task 4: 配置 Django Admin 展示

**Files:**
- Create: `core/admin.py`

- [ ] **Step 1: 创建 core/admin.py**

```python
from django.contrib import admin
from .models import StockSpot


@admin.register(StockSpot)
class StockSpotAdmin(admin.ModelAdmin):
    """股票日线数据 Admin 配置"""
    
    list_display = [
        'date', 'code', 'name', 'new_price',
        'change_rate', 'ups_downs', 'volume', 
        'deal_amount', 'turnoverrate'
    ]
    
    list_filter = ['date']
    
    search_fields = ['code', 'name']
    
    ordering = ['-date', 'code']
    
    list_per_page = 50
    
    # 所有字段只读（数据来自API，不允许手动修改）
    readonly_fields = [
        'date', 'code', 'name', 'new_price',
        'change_rate', 'ups_downs', 'volume',
        'deal_amount', 'amplitude', 'turnoverrate',
        'open_price', 'high_price', 'low_price', 'pre_close_price'
    ]
    
    # 详情页字段分组
    fieldsets = (
        ('基本信息', {
            'fields': ('date', 'code', 'name')
        }),
        ('价格信息', {
            'fields': ('open_price', 'high_price', 'low_price', 'new_price', 'pre_close_price')
        }),
        ('涨跌信息', {
            'fields': ('change_rate', 'ups_downs', 'amplitude')
        }),
        ('成交信息', {
            'fields': ('volume', 'deal_amount', 'turnoverrate')
        }),
    )
    
    # 不允许添加和删除（数据由脚本维护）
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False
```

- [ ] **Step 2: 验证 Admin 配置**

```bash
cd E:/everyday-stock && python manage.py check
```

Expected: `System check identified no issues (0 silenced).`

- [ ] **Step 3: 创建超级管理员账户**

```bash
cd E:/everyday-stock && python manage.py createsuperuser --username admin --email admin@local.com --noinput
```

（如果需要交互输入密码，可改为手动执行）

- [ ] **Step 4: 启动 Django 服务验证 Admin**

```bash
cd E:/everyday-stock && python manage.py runserver 0.0.0.0:8000
```

访问 `http://localhost:8000/admin/` 验证：
- 能登录 Admin 后台
- 看到 "股票基本数据" 菜单
- 点击进入 "每日股票数据" 列表页

- [ ] **Step 5: Commit**

```bash
git add core/admin.py
git commit -m "feat: 配置Django Admin股票数据展示"
```

---

## Task 5: 创建 fetch_basic.py 股票基础信息脚本

**Files:**
- Create: `scripts/__init__.py`
- Create: `scripts/fetch_basic.py`

- [ ] **Step 1: 创建 scripts 目录**

```bash
mkdir -p scripts
```

- [ ] **Step 2: 创建 scripts/__init__.py**

```python
# scripts package
```

- [ ] **Step 3: 创建 scripts/fetch_basic.py**

```python
#!/usr/bin/env python
"""
股票基础信息获取脚本
获取全部A股股票的基础信息（代码、名称、上市日期等）
"""
import os
import sys
import django

# 设置 Django 环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stock_project.settings')
django.setup()

import logging
from pathlib import Path
from django.conf import settings
from core.tushare_fetcher import TushareFetcher

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


def get_token() -> str:
    """获取 Tushare Token"""
    # 优先从环境变量获取
    token = os.environ.get('TUSHARE_TOKEN', '')
    
    # 其次从配置文件获取
    if not token:
        token_file = settings.TUSHARE_TOKEN_FILE
        if token_file.exists():
            token = token_file.read_text().strip()
    
    if not token:
        raise ValueError("Tushare Token 未配置，请设置环境变量或配置文件")
    
    return token


def main():
    """主函数：获取股票基础信息"""
    logging.info("开始获取股票基础信息...")
    
    try:
        token = get_token()
        fetcher = TushareFetcher(token)
        
        # 获取股票基础列表
        df = fetcher.get_stock_basic()
        
        if df.empty:
            logging.warning("股票基础列表为空")
            return
        
        logging.info(f"获取到 {len(df)} 只股票")
        logging.info(f"示例数据:\n{df.head()}")
        
        # 输出统计信息
        market_counts = df['market'].value_counts()
        logging.info(f"市场分布:\n{market_counts}")
        
        logging.info("股票基础信息获取完成")
    
    except Exception as e:
        logging.error(f"获取股票基础信息失败: {e}")
        raise


if __name__ == '__main__':
    main()
```

- [ ] **Step 4: 测试脚本运行**

```bash
cd E:/everyday-stock && python scripts/fetch_basic.py
```

Expected: 输出获取的股票数量和示例数据

- [ ] **Step 5: Commit**

```bash
git add scripts/
git commit -m "feat: 创建fetch_basic.py股票基础信息脚本"
```

---

## Task 6: 创建 fetch_realtime.py 当日数据更新脚本

**Files:**
- Create: `scripts/fetch_realtime.py`

- [ ] **Step 1: 创建 scripts/fetch_realtime.py**

```python
#!/usr/bin/env python
"""
当日股票数据更新脚本
获取当日实时行情数据并存储到数据库
"""
import os
import sys
import django
import datetime

# 设置 Django 环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stock_project.settings')
django.setup()

import logging
from django.conf import settings
from django.db import transaction
from core.models import StockSpot
from core.tushare_fetcher import TushareFetcher

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


def get_token() -> str:
    """获取 Tushare Token"""
    token = os.environ.get('TUSHARE_TOKEN', '')
    if not token:
        token_file = settings.TUSHARE_TOKEN_FILE
        if token_file.exists():
            token = token_file.read_text().strip()
    if not token:
        raise ValueError("Tushare Token 未配置")
    return token


def map_rt_k_to_model(df):
    """
    将 rt_k 数据映射到 StockSpot 模型字段
    
    :param df: rt_k 返回的 DataFrame
    :return: 处理后的 DataFrame
    """
    # 字段映射
    df = df.rename(columns={
        'close': 'new_price',
        'pct_chg': 'change_rate',
        'change': 'ups_downs',
        'vol': 'volume',
        'amount': 'deal_amount',
        'open': 'open_price',
        'high': 'high_price',
        'low': 'low_price',
        'pre_close': 'pre_close_price',
    })
    
    # 计算振幅
    if 'high_price' in df.columns and 'low_price' in df.columns and 'pre_close_price' in df.columns:
        df['amplitude'] = ((df['high_price'] - df['low_price']) / df['pre_close_price'] * 100).round(2)
    
    # 添加日期
    today = datetime.date.today()
    df['date'] = today
    
    return df


def save_to_database(df):
    """
    将数据保存到数据库
    
    :param df: 处理后的 DataFrame
    """
    if df.empty:
        logging.warning("数据为空，跳过保存")
        return
    
    today = datetime.date.today()
    
    # 删除当日旧数据
    deleted_count = StockSpot.objects.filter(date=today).delete()[0]
    if deleted_count > 0:
        logging.info(f"删除当日旧数据 {deleted_count} 条")
    
    # 批量插入
    records = []
    for _, row in df.iterrows():
        records.append(StockSpot(
            date=row.get('date', today),
            code=row.get('code', ''),
            name=row.get('name', ''),
            new_price=row.get('new_price'),
            change_rate=row.get('change_rate'),
            ups_downs=row.get('ups_downs'),
            volume=row.get('volume'),
            deal_amount=row.get('deal_amount'),
            amplitude=row.get('amplitude'),
            turnoverrate=row.get('turnoverrate'),
            open_price=row.get('open_price'),
            high_price=row.get('high_price'),
            low_price=row.get('low_price'),
            pre_close_price=row.get('pre_close_price'),
        ))
    
    with transaction.atomic():
        StockSpot.objects.bulk_create(records, batch_size=500)
    
    logging.info(f"保存当日数据 {len(records)} 条")


def main():
    """主函数：获取并保存当日数据"""
    logging.info("开始获取当日股票数据...")
    
    try:
        token = get_token()
        fetcher = TushareFetcher(token)
        
        # 获取实时行情
        df = fetcher.get_realtime_quote()
        
        if df.empty:
            logging.warning("实时行情数据为空")
            return
        
        logging.info(f"获取到 {len(df)} 条实时数据")
        
        # 映射字段
        df = map_rt_k_to_model(df)
        
        # 保存到数据库
        save_to_database(df)
        
        logging.info("当日数据更新完成")
    
    except Exception as e:
        logging.error(f"当日数据更新失败: {e}")
        raise


if __name__ == '__main__':
    main()
```

- [ ] **Step 2: 测试脚本运行**

```bash
cd E:/everyday-stock && python scripts/fetch_realtime.py
```

Expected: 输出获取数据数量和保存记录数

- [ ] **Step 3: 验证数据库数据**

```bash
mysql -u root -proot -e "SELECT COUNT(*) FROM instockdb.cn_stock_spot;"
```

Expected: 显示记录数 > 0

- [ ] **Step 4: 验证 Admin 页面显示数据**

访问 `http://localhost:8000/admin/core/stockspot/`

Expected: 看到股票数据列表

- [ ] **Step 5: Commit**

```bash
git add scripts/fetch_realtime.py
git commit -m "feat: 创建fetch_realtime.py当日数据更新脚本"
```

---

## Task 7: 创建 fetch_history.py 历史数据回补脚本

**Files:**
- Create: `scripts/fetch_history.py`

- [ ] **Step 1: 创建 scripts/fetch_history.py**

```python
#!/usr/bin/env python
"""
历史股票数据回补脚本
回补指定日期区间的历史日线数据
"""
import os
import sys
import django
import datetime
import argparse

# 设置 Django 环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stock_project.settings')
django.setup()

import logging
from django.conf import settings
from django.db import transaction
from core.models import StockSpot
from core.tushare_fetcher import TushareFetcher

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


def get_token() -> str:
    """获取 Tushare Token"""
    token = os.environ.get('TUSHARE_TOKEN', '')
    if not token:
        token_file = settings.TUSHARE_TOKEN_FILE
        if token_file.exists():
            token = token_file.read_text().strip()
    if not token:
        raise ValueError("Tushare Token 未配置")
    return token


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='历史股票数据回补')
    parser.add_argument('start_date', nargs='?', help='开始日期 YYYY-MM-DD，默认近3年')
    parser.add_argument('end_date', nargs='?', help='结束日期 YYYY-MM-DD，默认今天')
    return parser.parse_args()


def get_date_range(args):
    """计算日期范围"""
    today = datetime.date.today()
    
    if args.start_date:
        start = datetime.datetime.strptime(args.start_date, '%Y-%m-%d').date()
    else:
        # 默认近3年
        start = today - datetime.timedelta(days=3*365)
    
    if args.end_date:
        end = datetime.datetime.strptime(args.end_date, '%Y-%m-%d').date()
    else:
        end = today
    
    return start, end


def map_daily_to_model(df):
    """
    将 daily 数据映射到 StockSpot 模型字段
    
    :param df: daily 返回的 DataFrame
    :return: 处理后的 DataFrame
    """
    # 字段映射
    df = df.rename(columns={
        'close': 'new_price',
        'pct_chg': 'change_rate',
        'change': 'ups_downs',
        'vol': 'volume',
        'amount': 'deal_amount',
        'open': 'open_price',
        'high': 'high_price',
        'low': 'low_price',
        'pre_close': 'pre_close_price',
    })
    
    # 计算振幅
    if 'high_price' in df.columns and 'low_price' in df.columns and 'pre_close_price' in df.columns:
        df['amplitude'] = ((df['high_price'] - df['low_price']) / df['pre_close_price'] * 100).round(2)
    
    return df


def fetch_stock_names(fetcher):
    """获取股票名称映射"""
    basic_df = fetcher.get_stock_basic()
    if basic_df.empty:
        return {}
    return dict(zip(basic_df['code'], basic_df['name']))


def save_daily_data(df, stock_names):
    """
    保存单日数据到数据库
    
    :param df: 单日数据 DataFrame
    :param stock_names: 股票名称映射字典
    """
    if df.empty:
        return 0
    
    # 映射字段
    df = map_daily_to_model(df)
    
    # 添加股票名称
    df['name'] = df['code'].map(stock_names)
    
    # 获取日期
    trade_date = df['date'].iloc[0] if 'date' in df.columns and len(df) > 0 else None
    
    if trade_date is None:
        return 0
    
    # 删除该日旧数据
    StockSpot.objects.filter(date=trade_date).delete()
    
    # 批量插入
    records = []
    for _, row in df.iterrows():
        records.append(StockSpot(
            date=row.get('date'),
            code=row.get('code', ''),
            name=row.get('name', ''),
            new_price=row.get('new_price'),
            change_rate=row.get('change_rate'),
            ups_downs=row.get('ups_downs'),
            volume=row.get('volume'),
            deal_amount=row.get('deal_amount'),
            amplitude=row.get('amplitude'),
            turnoverrate=row.get('turnoverrate'),
            open_price=row.get('open_price'),
            high_price=row.get('high_price'),
            low_price=row.get('low_price'),
            pre_close_price=row.get('pre_close_price'),
        ))
    
    with transaction.atomic():
        StockSpot.objects.bulk_create(records, batch_size=500)
    
    return len(records)


def main():
    """主函数：回补历史数据"""
    args = parse_args()
    start_date, end_date = get_date_range(args)
    
    logging.info(f"开始回补历史数据: {start_date} 到 {end_date}")
    
    try:
        token = get_token()
        fetcher = TushareFetcher(token)
        
        # 获取交易日历
        start_str = start_date.strftime('%Y%m%d')
        end_str = end_date.strftime('%Y%m%d')
        trade_dates = fetcher.get_trade_calendar(start_str, end_str)
        
        if not trade_dates:
            logging.warning("交易日历为空")
            return
        
        logging.info(f"共有 {len(trade_dates)} 个交易日")
        
        # 获取股票名称映射
        stock_names = fetch_stock_names(fetcher)
        logging.info(f"获取到 {len(stock_names)} 个股票名称")
        
        # 按日期获取数据
        total_saved = 0
        for trade_date in sorted(trade_dates):
            trade_date_str = trade_date.replace('-', '')
            
            logging.info(f"获取 {trade_date} 数据...")
            
            df = fetcher.get_daily_quote(trade_date_str)
            
            if df.empty:
                logging.warning(f"{trade_date} 数据为空，跳过")
                continue
            
            saved_count = save_daily_data(df, stock_names)
            total_saved += saved_count
            
            logging.info(f"{trade_date} 保存 {saved_count} 条数据")
        
        logging.info(f"历史数据回补完成，共保存 {total_saved} 条数据")
    
    except Exception as e:
        logging.error(f"历史数据回补失败: {e}")
        raise


if __name__ == '__main__':
    main()
```

- [ ] **Step 2: 测试脚本运行（获取单个日期）**

```bash
cd E:/everyday-stock && python scripts/fetch_history.py 2026-05-20 2026-05-21
```

Expected: 输出获取交易日数量和保存数据数量

- [ ] **Step 3: 验证数据库数据量增加**

```bash
mysql -u root -proot -e "SELECT date, COUNT(*) FROM instockdb.cn_stock_spot GROUP BY date ORDER BY date DESC LIMIT 5;"
```

Expected: 显示多个日期的数据量

- [ ] **Step 4: Commit**

```bash
git add scripts/fetch_history.py
git commit -m "feat: 创建fetch_history.py历史数据回补脚本"
```

---

## Task 8: 集成测试与验证

**Files:**
- Modify: `core/tests.py`（添加集成测试）

- [ ] **Step 1: 添加集成测试到 core/tests.py**

```python
class IntegrationTestCase(TestCase):
    """集成测试：验证数据流程"""
    
    def test_database_has_data(self):
        """测试数据库是否有数据"""
        from core.models import StockSpot
        count = StockSpot.objects.count()
        self.assertGreater(count, 0, "数据库中没有股票数据")
    
    def test_stock_spot_model_query(self):
        """测试模型查询"""
        from core.models import StockSpot
        from datetime import date
        
        # 查询最新日期
        latest = StockSpot.objects.order_by('-date').first()
        if latest:
            self.assertIsNotNone(latest.code)
            self.assertIsNotNone(latest.date)
    
    def test_unique_constraint(self):
        """测试唯一约束"""
        from core.models import StockSpot
        from datetime import date
        from django.db import IntegrityError
        
        # 尝试插入重复数据
        existing = StockSpot.objects.first()
        if existing:
            duplicate = StockSpot(
                date=existing.date,
                code=existing.code,
                name=existing.name
            )
            try:
                duplicate.save()
                self.fail("应该触发唯一约束错误")
            except IntegrityError:
                pass  # 预期行为
```

- [ ] **Step 2: 运行所有测试**

```bash
cd E:/everyday-stock && python manage.py test core -v 2
```

Expected: 所有测试 PASS

- [ ] **Step 3: 验证 Admin 功能完整性**

访问 `http://localhost:8000/admin/core/stockspot/` 验证：
- 列表显示正常
- 搜索功能正常
- 日期筛选功能正常
- 分页功能正常

- [ ] **Step 4: Commit**

```bash
git add core/tests.py
git commit -m "test: 添加集成测试验证数据流程"
```

---

## Task 9: 文档和清理

**Files:**
- Create: `README.md`（可选）
- Final commit

- [ ] **Step 1: 创建简要 README.md**

```markdown
# 股票基础数据获取系统

## 功能
- 从 Tushare Pro API 获取全A股日线数据
- 存储到 MySQL 数据库
- Django Admin 数据展示

## 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置数据库
确保 MySQL 已创建 `instockdb` 数据库

### 3. 初始化数据库
```bash
python manage.py migrate
python manage.py createsuperuser
```

### 4. 获取数据
```bash
# 当日数据
python scripts/fetch_realtime.py

# 历史数据（近3年）
python scripts/fetch_history.py
```

### 5. 启动 Web 服务
```bash
python manage.py runserver
```

访问 http://localhost:8000/admin/
```

- [ ] **Step 2: 最终 commit**

```bash
git add README.md
git commit -m "docs: 添加项目 README"
```

---

## Self-Review Checklist

**1. Spec Coverage:**
- [x] 项目结构创建 - Task 1
- [x] Django 项目初始化 - Task 1
- [x] Core App 和数据模型 - Task 2
- [x] TushareFetcher 数据获取类 - Task 3
- [x] Django Admin 配置 - Task 4
- [x] fetch_basic.py 脚本 - Task 5
- [x] fetch_realtime.py 脚本 - Task 6
- [x] fetch_history.py 脚本 - Task 7
- [x] 集成测试 - Task 8
- [x] 文档 - Task 9

**2. Placeholder Scan:**
- [x] 无 TBD/TODO
- [x] 无 "implement later"
- [x] 无 "add error handling" 等空泛描述
- [x] 每个步骤都有具体代码

**3. Type Consistency:**
- [x] StockSpot 模型字段与 TushareFetcher 映射一致
- [x] date 字段统一使用 DateField/date 类型
- [x] code 字段统一使用 VARCHAR(6)/CharField(max_length=6)

---

*Plan Version: 1.0*
*Created: 2026-05-21*