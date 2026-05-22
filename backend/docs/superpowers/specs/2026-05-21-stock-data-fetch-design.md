# 股票基础数据获取系统设计文档

## 1. 项目概述

### 1.1 目标
构建一个股票数据获取系统，实现：
- 从 Tushare Pro API 获取全A股市场日线数据
- 存储到本地 MySQL 数据库（兼容 my-stock 项目）
- 通过 Django Admin 提供数据展示页面
- 支持脚本方式定时更新数据

### 1.2 数据源
Tushare Pro API，使用3个接口：
- 股票基础信息（stock_basic）
- A股实时日线（rt_k）
- 历史日线行情（daily）

### 1.3 数据范围
- 全A股市场：约5000只股票
- 历史数据：近3年（约750个交易日）
- 预估数据量：约375万条记录

---

## 2. 系统架构

### 2.1 项目结构
```
everyday-stock/
├── config/
│   └── tushare_token.txt       # Tushare Token配置文件
├── stock_project/              # Django项目配置
│   ├── settings.py             # Django配置（数据库、时区等）
│   ├── urls.py                 # URL路由
│   └── wsgi.py                 # WSGI入口
├── core/                       # 核心数据模块（Django App）
│   ├── models.py               # 数据模型定义
│   ├── admin.py                # Django Admin配置
│   ├── apps.py                 # App配置
│   ├── tushare_fetcher.py      # Tushare API封装
│   ├── database.py             # 数据库工具函数
│   └── tablestructure.py       # 表结构定义（兼容my-stock）
│   ├── migrations/             # Django迁移文件
│   └── __init__.py
├── scripts/                    # 定时任务脚本
│   ├── fetch_history.py        # 历史数据回补（近3年）
│   ├── fetch_realtime.py       # 当日数据更新
│   └── fetch_basic.py          # 股票基础信息获取
│   └── __init__.py
├── manage.py                   # Django管理脚本
├── requirements.txt            # Python依赖
└── docs/
    └── superpowers/
        └── specs/
            └── 2026-05-21-stock-data-fetch-design.md
```

### 2.2 技术栈
| 层级 | 技术 | 说明 |
|------|------|------|
| 数据获取 | Tushare Pro API | 股票数据源 |
| 数据存储 | MySQL | 本地数据库，数据库名：instockdb |
| Web框架 | Django 4.x | Python Web框架 |
| Web展示 | Django Admin | 自带后台管理界面 |
| 数据处理 | Pandas | DataFrame处理 |

---

## 3. 数据库设计

### 3.1 表结构
使用单表存储方案，表名：`cn_stock_spot`

**设计原则：**
- 兼容 my-stock 项目的 `cn_stock_spot` 表结构
- 后续可直接使用 my-stock 的指标、策略分析模块

**字段定义：**
| 字段名 | 类型 | 说明 | 索引 |
|--------|------|------|------|
| date | DATE | 交易日期 | 主键(1) |
| code | VARCHAR(6) | 股票代码 | 主键(2), 索引 |
| name | VARCHAR(20) | 股票名称 | - |
| new_price | FLOAT | 最新价/收盘价 | - |
| change_rate | FLOAT | 涨跌幅(%) | - |
| ups_downs | FLOAT | 涨跌额 | - |
| volume | BIGINT | 成交量(股) | - |
| deal_amount | BIGINT | 成交额(元) | - |
| amplitude | FLOAT | 振幅(%) | - |
| turnoverrate | FLOAT | 换手率(%) | - |
| open_price | FLOAT | 开盘价 | - |
| high_price | FLOAT | 最高价 | - |
| low_price | FLOAT | 最低价 | - |
| pre_close_price | FLOAT | 昨收价 | - |

**索引设计：**
```sql
PRIMARY KEY (date, code)        -- 复合主键，防止重复
INDEX idx_code_date (code, date) -- 按股票查询历史
```

### 3.2 Django Model
```python
class StockSpot(models.Model):
    date = models.DateField(verbose_name='日期')
    code = models.CharField(max_length=6, verbose_name='代码')
    name = models.CharField(max_length=20, verbose_name='名称')
    new_price = models.FloatField(verbose_name='最新价', null=True)
    change_rate = models.FloatField(verbose_name='涨跌幅', null=True)
    # ... 其他字段
    
    class Meta:
        db_table = 'cn_stock_spot'
        verbose_name = '每日股票数据'
        verbose_name_plural = '股票基本数据'
        unique_together = ['date', 'code']
        indexes = [
            models.Index(fields=['code', 'date']),
        ]
```

---

## 4. 数据获取模块

### 4.1 TushareFetcher 类设计
封装 Tushare API 调用，提供以下方法：

| 方法 | 功能 | 调用接口 |
|------|------|----------|
| `get_stock_basic()` | 获取股票基础列表 | stock_basic |
| `get_realtime_quote()` | 获取实时行情 | rt_k |
| `get_daily_quote(date)` | 获取指定日期日线 | daily |
| `get_trade_calendar()` | 获取交易日历 | trade_cal |

**特性：**
- 限流控制：每次调用间隔 0.2 秒（Tushare限制500次/分钟）
- 重试机制：失败后最多重试3次
- 分批获取：rt_k接口按市场分批（6*.SH, 3*.SZ, 0*.SZ, 688*.SH, 9*.BJ）

### 4.2 数据处理流程
```
Tushare API → DataFrame处理 → 字段映射 → MySQL存储
```

**字段映射（Tushare → MySQL）：**
| Tushare字段 | MySQL字段 | 处理说明 |
|-------------|-----------|----------|
| ts_code | code | 去掉后缀(.SH/.SZ) |
| trade_date | date | 格式化YYYYMMDD→YYYY-MM-DD |
| close | new_price | 直接映射 |
| pct_chg | change_rate | 直接映射 |
| vol | volume | 单位转换：手→股(×100) |
| amount | deal_amount | 单位转换：千元→元(×1000) |

---

## 5. 定时脚本设计

### 5.1 fetch_history.py（历史数据回补）
**功能：** 回补近3年历史日线数据

**运行方式：**
```bash
# 指定日期区间
python scripts/fetch_history.py 2023-05-21 2026-05-21

# 指定单个日期
python scripts/fetch_history.py 2023-05-21

# 默认近3年
python scripts/fetch_history.py
```

**处理逻辑：**
1. 获取交易日列表（排除非交易日）
2. 按日期循环获取日线数据
3. 数据处理后批量插入MySQL
4. 已存在数据跳过或更新

### 5.2 fetch_realtime.py（当日数据更新）
**功能：** 更新当日最新数据

**运行方式：**
```bash
python scripts/fetch_realtime.py
```

**定时任务配置：**
- 盘中：每1.5小时执行一次（9:30-15:00）
- 收盘后：执行一次（15:05）

**处理逻辑：**
1. 判断当前是否交易时间
2. 获取最新实时数据（rt_k接口）
3. 更新或插入当日数据
4. 记录更新时间

### 5.3 fetch_basic.py（股票基础信息）
**功能：** 获取股票基础列表（代码、名称、上市日期等）

**运行方式：**
```bash
python scripts/fetch_basic.py
```

**处理逻辑：**
1. 调用 stock_basic 接口
2. 存储到 cn_stock_basic 表（或内存缓存）

---

## 6. Django Admin 配置

### 6.1 Admin 展示设计
**一级菜单：** 股票基本数据
**二级菜单：** 每日股票数据

**Admin Model 配置：**
```python
class StockSpotAdmin(admin.ModelAdmin):
    list_display = ['date', 'code', 'name', 'new_price', 
                    'change_rate', 'volume', 'deal_amount']
    list_filter = ['date']              # 按日期筛选
    search_fields = ['code', 'name']    # 搜索框
    ordering = ['-date', 'code']        # 默认排序
    list_per_page = 50                  # 分页大小
    
    # 只读字段（数据不允许手动修改）
    readonly_fields = [f.name for f in StockSpot._meta.fields]
```

### 6.2 Web访问地址
```
http://localhost:8000/admin/
登录后 → 股票基本数据 → 每日股票数据
```

---

## 7. 配置管理

### 7.1 Tushare Token 配置
存储位置：`config/tushare_token.txt`

**加载优先级：**
1. 环境变量 `TUSHARE_TOKEN`
2. 配置文件 `config/tushare_token.txt`

### 7.2 MySQL 配置
存储位置：`stock_project/settings.py`

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'instockdb',
        'USER': 'root',
        'PASSWORD': 'root',
        'HOST': 'localhost',
        'PORT': 3306,
        'CHARSET': 'utf8mb4',
    }
}
```

---

## 8. 依赖清单

```
django>=4.0
tushare
pandas
pymysql
sqlalchemy
```

---

## 9. 兼容性说明

### 9.1 与 my-stock 项目兼容
- 数据库表名：`cn_stock_spot`（与my-stock一致）
- 字段命名：与my-stock `TABLE_CN_STOCK_SPOT` 结构对齐
- 后续可直接使用 my-stock 的指标计算、策略分析模块

### 9.2 后续扩展预留
- 指标数据：可扩展 `cn_stock_indicators` 表
- 策略分析：可扩展 `cn_stock_strategy_*` 表
- K线形态：可扩展 `cn_stock_pattern` 表

---

## 10. 实施步骤概要

1. 创建 Django 项目和 App
2. 配置数据库连接
3. 创建数据模型（Model）
4. 实现 TushareFetcher 数据获取类
5. 实现定时脚本（fetch_history, fetch_realtime, fetch_basic）
6. 配置 Django Admin 展示
7. 测试数据获取和展示
8. 配置 Windows 定时任务

---

*文档版本：1.0*
*创建日期：2026-05-21*