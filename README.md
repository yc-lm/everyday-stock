# 股票基础数据获取系统

## 功能
- 从 Tushare Pro API 获取全A股日线数据
- 存储到 MySQL 数据库（兼容 my-stock 项目）
- Django Admin 数据展示
- 股票基础信息单独存储（cn_stock_basic表）

## 技术栈
- Django 3.2 LTS
- Tushare Pro API
- MySQL 5.7+
- Pandas

## 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置数据库
确保 MySQL 已创建 `instockdb` 数据库：
```sql
CREATE DATABASE instockdb CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
```

修改 `stock_project/settings.py` 中的数据库密码。

### 3. 配置 Tushare Token
编辑 `config/tushare_token.txt`，填入你的 Tushare Pro Token。

### 4. 初始化数据库
```bash
python manage.py migrate
python manage.py createsuperuser
```

### 5. 一键初始化数据（推荐）

```bash
# 执行完整初始化：股票基础信息 + 当日数据 + 近30天历史数据
python scripts/init_all.py
```

详见：[初始化指南](docs/初始化指南.md)

### 6. 单独执行脚本（可选）

#### 股票基础信息
```bash
python scripts/fetch_stock_basic.py
```

#### 当日数据
```bash
python scripts/fetch_realtime.py
```

#### 近30天历史数据
```bash
python scripts/fetch_history.py
```

#### 指定日期区间
```bash
python scripts/fetch_history.py 2023-05-21 2026-05-21
```

### 7. 启动 Web 服务
```bash
python manage.py runserver
```

访问 http://localhost:8000/admin/

## 数据库表结构

### cn_stock_spot（股票日线数据）
联合主键：(date, code)

| 字段 | 类型 | 说明 |
|------|------|------|
| date | DATE | 交易日期 |
| code | VARCHAR(6) | 股票代码 |
| new_price | FLOAT | 收盘价 |
| change_rate | FLOAT | 涨跌幅(%) |
| ups_downs | FLOAT | 涨跌额 |
| volume | BIGINT | 成交量(股) |
| deal_amount | BIGINT | 成交额(元) |
| amplitude | FLOAT | 振幅(%) |
| turnoverrate | FLOAT | 换手率(%) |
| open_price | FLOAT | 开盘价 |
| high_price | FLOAT | 最高价 |
| low_price | FLOAT | 最低价 |
| pre_close_price | FLOAT | 昨收价 |

**注意：** name 字段已移除，股票名称通过 `cn_stock_basic` 表获取。

### cn_stock_basic（股票基础信息）
主键：code

| 字段 | 类型 | 说明 |
|------|------|------|
| code | VARCHAR(6) | 股票代码（主键） |
| ts_code | VARCHAR(10) | TS代码（如 000001.SZ） |
| name | VARCHAR(20) | 票名称 |
| fullname | VARCHAR(50) | 股票全称 |
| area | VARCHAR(10) | 地域 |
| industry | VARCHAR(20) | 所属行业 |
| market | VARCHAR(10) | 市场类型（主板/创业板/科创板） |
| exchange | VARCHAR(10) | 交易所代码（SSE/SZSE/BSE） |
| list_status | VARCHAR(1) | 上市状态（L上市/D退市） |
| list_date | DATE | 上市日期 |
| delist_date | DATE | 退市日期 |
| is_hs | VARCHAR(1) | 沪深港通标的 |

## 定时任务配置

使用 Windows 任务计划程序：
- 股票基础信息：每周执行 `fetch_stock_basic.py`
- 盘中更新：每1.5小时执行 `fetch_realtime.py`
- 收盘后：每日15:05执行 `fetch_realtime.py`

## 兼容性

数据库表结构与 my-stock 项目兼容：
- `cn_stock_spot` 使用联合主键 (date, code)
- 字段命名与 my-stock 一致
- 后续可直接使用 my-stock 的指标、策略分析模块

## 项目结构

```
everyday-stock/
├── config/                 # 配置文件目录
│   └── tushare_token.txt   # Tushare Token 配置
├── core/                   # Django 应用
│   ├── models.py          # 数据模型（StockSpot, StockBasic）
│   ├── admin.py           # Admin 配置
│   ├── tushare_fetcher.py # Tushare API 封装
│   └── migrations/        # 数据库迁移
│       └── 0003_joint_primary_key.py  # 联合主键迁移
├── docs/                   # 文档目录
│   └── 初始化指南.md       # 项目初始化说明
├── scripts/               # 数据获取脚本
│   ├── init_all.py        # 一键初始化脚本
│   ├── fetch_stock_basic.py # 股票基础信息获取
│   ├── fetch_realtime.py    # 当日数据获取
│   └── fetch_history.py     # 历史数据获取
│   └── check_table.py       # 表结构检查
├── stock_project/         # Django 项目配置
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── manage.py              # Django 管理脚本
└── requirements.txt       # Python 依赖
```

## 注意事项

1. Tushare Pro API 需要 token，请在 https://tushare.pro 注册获取
2. `stock_basic` 接口限制 1次/小时，首次运行后可暂不重复执行
3. 历史数据首次获取建议分批进行，避免超时
4. 股票名称通过 `cn_stock_basic` 表关联获取，Admin 列表会自动显示

## License

MIT