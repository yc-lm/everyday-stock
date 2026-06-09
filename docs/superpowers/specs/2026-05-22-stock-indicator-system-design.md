# 股票技术指标系统设计文档

**文档版本**: v1.0
**创建日期**: 2026-05-22
**作者**: Claude Code
**状态**: 待审核

---

## 1. 项目概述

### 1.1 背景
当前股票详情页面K线图无法正常显示，原因是前后端数据结构不匹配：
- 后端返回 `history` 字段，前端期望 `kline` 字段
- 缺少均线数据（MA5/MA10/MA20）
- 换手率数据全部为 NULL（接口不返回）

### 1.2 目标
实现完整的技术指标系统，包括：
1. **数据存储**：创建专门的指标数据表
2. **指标计算**：使用 talib 计算专业技术指标
3. **定时任务**：统一管理的任务调度系统
4. **日志记录**：任务执行情况监控
5. **前端展示**：K线图 + 指标切换功能

### 1.3 参考项目
参考 `E:\my-stock` 项目的技术指标实现：
- 使用 talib 库计算 60+ 个技术指标
- 存储在独立的 `cn_stock_indicators` 表
- 提供 Web 展示和查询接口

---

## 2. 系统架构

### 2.1 整体架构图

```
数据层
├── cn_stock_spot（已有）- 盘中实时价格数据
├── cn_stock_daily_basic（新建）- 收盘后完整基本面数据
├── cn_stock_indicators（新建）- 技术指标数据
└── cn_job_logs（新建）- 任务执行日志

计算层
├── backend/services/indicator.py - 指标计算服务
└── backend/jobs/ - 统一任务调度
    ├── scheduler.py - APScheduler 配置
    ├── jobs_config.yaml - 任务配置文件
    └── tasks/
        ├── fetch_realtime.py - 实时数据获取
        ├── fetch_daily_basic.py - 基本面数据获取
        ├── calculate_indicators.py - 指标计算
        └── base_task.py - 任务基类（日志记录）

API层
├── backend/routers/stock.py - 股票数据接口
├── backend/routers/system.py - 系统管理接口
└── backend/schemas/ - 数据模型定义

前端层
├── frontend/src/pages/stock/detail/ - 股票详情页
├── frontend/src/components/StockChart.vue - K线图组件
└── frontend/src/pages/system/logs/ - 任务日志页
```

### 2.2 数据流程

```
盘中实时数据流：
10:00 → fetch_realtime_morning → cn_stock_spot
13:30 → fetch_realtime_afternoon → cn_stock_spot

收盘完整数据流：
15:10 → fetch_daily_basic → cn_stock_daily_basic
       → calculate_indicators → cn_stock_indicators

前端查询流：
用户访问 → API接口 → 查询数据库 → 返回前端展示
```

---

## 3. 数据库设计

### 3.1 cn_stock_daily_basic 表（新建）

**用途**：存储每日完整基本面数据（换手率、估值、市值）

**表结构**：
```sql
CREATE TABLE cn_stock_daily_basic (
  trade_date DATE NOT NULL COMMENT '交易日期',
  ts_code VARCHAR(10) NOT NULL COMMENT 'TS股票代码',
  code VARCHAR(6) COMMENT '股票代码',

  -- 价格数据
  close FLOAT COMMENT '当日收盘价',

  -- 换手率相关
  turnover_rate FLOAT COMMENT '换手率（%）',
  turnover_rate_f FLOAT COMMENT '换手率（自由流通股）',
  volume_ratio FLOAT COMMENT '量比',

  -- 估值指标
  pe FLOAT COMMENT '市盈率（总市值/净利润）',
  pe_ttm FLOAT COMMENT '市盈率TTM',
  pb FLOAT COMMENT '市净率',
  ps FLOAT COMMENT '市销率',
  ps_ttm FLOAT COMMENT '市销率TTM',
  dv_ratio FLOAT COMMENT '股息率（%）',
  dv_ttm FLOAT COMMENT '股息率TTM（%）',

  -- 股本结构
  total_share BIGINT COMMENT '总股本（万股）',
  float_share BIGINT COMMENT '流通股本（万股）',
  free_share BIGINT COMMENT '自由流通股本（万股）',

  -- 市值数据
  total_mv BIGINT COMMENT '总市值（万元）',
  circ_mv BIGINT COMMENT '流通市值（万元）',

  PRIMARY KEY (trade_date, ts_code),
  INDEX idx_code (code),
  INDEX idx_trade_date (trade_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='股票每日基本面数据';
```

**数据来源**：Tushare `daily_basic` 接口
- 接口权限：至少 2000 积分
- 更新时间：交易日每日 15:00～17:00
- 单次请求最大 6000 条数据

### 3.2 cn_stock_indicators 表（新建）

**用途**：存储技术指标计算结果

**表结构**：
```sql
CREATE TABLE cn_stock_indicators (
  date DATE NOT NULL COMMENT '交易日期',
  code VARCHAR(6) NOT NULL COMMENT '股票代码',

  -- 均线指标
  ma5 FLOAT COMMENT '5日均线',
  ma10 FLOAT COMMENT '10日均线',
  ma20 FLOAT COMMENT '20日均线',
  ma60 FLOAT COMMENT '60日均线',

  -- MACD指标
  macd FLOAT COMMENT 'DIF线',
  macds FLOAT COMMENT 'DEA线',
  macdh FLOAT COMMENT 'MACD柱',

  -- KDJ指标
  kdjk FLOAT COMMENT 'K值',
  kdjd FLOAT COMMENT 'D值',
  kdjj FLOAT COMMENT 'J值',

  -- RSI指标
  rsi_6 FLOAT COMMENT '6日RSI',
  rsi_12 FLOAT COMMENT '12日RSI',
  rsi FLOAT COMMENT '14日RSI',
  rsi_24 FLOAT COMMENT '24日RSI',

  -- BOLL指标
  boll_ub FLOAT COMMENT '布林上轨',
  boll FLOAT COMMENT '布林中轨',
  boll_lb FLOAT COMMENT '布林下轨',

  -- 其他常用指标
  wr_6 FLOAT COMMENT '6日威廉指标',
  wr_10 FLOAT COMMENT '10日威廉指标',
  cci FLOAT COMMENT '顺势指标',
  atr FLOAT COMMENT '均幅指标',
  obv FLOAT COMMENT '能量潮指标',

  -- 成交量均线
  vol_5 FLOAT COMMENT '5日成交量均线',
  vol_10 FLOAT COMMENT '10日成交量均线',

  PRIMARY KEY (date, code),
  INDEX idx_code (code),
  INDEX idx_date (date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='股票技术指标数据';
```

**数据来源**：基于 `cn_stock_daily_basic` 表数据计算
- 计算工具：talib（TA-Lib）
- 计算时机：每日收盘数据获取后立即计算
- 计算逻辑：参考 `E:\my-stock\instock\core\indicator\calculate_indicator.py`

### 3.3 cn_job_logs 表（新建）

**用途**：记录定时任务执行日志

**表结构**：
```sql
CREATE TABLE cn_job_logs (
  id INT AUTO_INCREMENT PRIMARY KEY COMMENT '日志ID',

  -- 任务信息
  job_name VARCHAR(50) NOT NULL COMMENT '任务名称',
  job_type VARCHAR(20) COMMENT '任务类型（cron/interval）',
  start_time DATETIME NOT NULL COMMENT '开始时间',
  end_time DATETIME COMMENT '结束时间',
  duration FLOAT COMMENT '执行时长（秒）',

  -- 执行结果
  status VARCHAR(20) NOT NULL COMMENT '执行状态（success/failed/running）',
  success_count INT DEFAULT 0 COMMENT '成功记录数',
  error_count INT DEFAULT 0 COMMENT '失败记录数',

  -- 详细信息
  error_message TEXT COMMENT '错误信息',
  log_detail TEXT COMMENT '详细日志',

  INDEX idx_job_name (job_name),
  INDEX idx_start_time (start_time),
  INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='定时任务执行日志';
```

---

## 4. 任务调度设计

### 4.1 任务配置

**文件位置**：`backend/jobs/jobs_config.yaml`

```yaml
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

### 4.2 任务执行逻辑

**fetch_daily_basic 任务流程**：

```python
def fetch_daily_basic():
    """收盘后完整数据获取任务"""

    # 1. 获取基本面数据
    fetch_daily_basic_data()

    # 2. 立即计算技术指标
    calculate_all_indicators()

    # 3. 更新任务状态
    update_job_status()
```

### 4.3 日志记录机制

**任务基类**：`backend/jobs/tasks/base_task.py`

```python
class BaseTask:
    """任务基类，自动记录执行日志"""

    def execute(self):
        log = JobLog(
            job_name=self.name,
            start_time=datetime.now(),
            status='running'
        )

        try:
            result = self.run()

            # 记录成功
            log.end_time = datetime.now()
            log.duration = (log.end_time - log.start_time).total_seconds()
            log.status = 'success'
            log.success_count = result.get('success_count', 0)
            log.log_detail = result.get('detail', '')

        except Exception as e:
            # 记录失败
            log.end_time = datetime.now()
            log.duration = (log.end_time - log.start_time).total_seconds()
            log.status = 'failed'
            log.error_message = str(e)
            log.error_count = 1

        # 保存日志到数据库
        db.add(log)
        db.commit()
```

---

## 5. API接口设计

### 5.1 股票详情接口（修改）

**接口路径**：`GET /api/stock/detail/{code}/`

**修改内容**：
- 返回字段从 `history` 改为 `kline`
- 包含均线数据 `ma5/ma10/ma20`

**请求参数**：
```
code: string - 股票代码（必填）
days: int - 历史数据天数（默认30，范围1-365）
```

**响应结构**：
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "basic": {
      "code": "000001",
      "name": "平安银行",
      "industry": "银行",
      "market": "主板"
    },
    "kline": [
      {
        "date": "2026-05-22",
        "open": 11.50,
        "high": 11.80,
        "low": 11.40,
        "close": 11.70,
        "volume": 12345678,
        "change_rate": 1.5,
        "ma5": 11.65,
        "ma10": 11.60,
        "ma20": 11.55
      }
    ],
    "stats": {
      "total_change_rate": 5.2,
      "max_gain": 3.5,
      "max_loss": -2.1,
      "avg_volume": 15000000
    }
  }
}
```

### 5.2 基本面数据接口（新增）

**接口路径**：`GET /api/stock/basic/{code}/`

**用途**：查询换手率、估值、市值数据

**请求参数**：
```
code: string - 股票代码（必填）
days: int - 历史数据天数（默认30）
```

**响应结构**：
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "basic": {...},
    "daily_basic": [
      {
        "date": "2026-05-22",
        "close": 11.70,
        "turnover_rate": 1.5,
        "volume_ratio": 0.8,
        "pe": 8.5,
        "pe_ttm": 8.2,
        "pb": 0.9,
        "total_mv": 2500000,
        "circ_mv": 1500000
      }
    ],
    "latest": {
      "turnover_rate": 1.5,
      "pe": 8.5,
      "pb": 0.9,
      "total_mv": 2500000
    }
  }
}
```

### 5.3 技术指标接口（新增）

**接口路径**：`GET /api/stock/indicators/{code}/`

**用途**：查询技术指标数据

**请求参数**：
```
code: string - 股票代码（必填）
days: int - 历史数据天数（默认30）
indicators: string - 指标类型（逗号分隔，如：ma,macd,kdj）
```

**支持的指标类型**：
- `ma`: 均线（ma5/10/20/60）
- `macd`: MACD指标
- `kdj`: KDJ指标
- `rsi`: RSI指标
- `boll`: 布林带
- `all`: 所有指标

**响应结构**：
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "basic": {...},
    "indicators": [
      {
        "date": "2026-05-22",
        "ma5": 11.65,
        "ma10": 11.60,
        "ma20": 11.55,
        "macd": 0.15,
        "macds": 0.10,
        "macdh": 0.05,
        "kdjk": 75.5,
        "kdjd": 70.2,
        "kdjj": 85.9
      }
    ]
  }
}
```

### 5.4 任务日志接口（新增）

**接口路径**：`GET /api/jobs/logs/`

**用途**：查询任务执行日志

**请求参数**：
```
job_name: string - 任务名称筛选（可选）
status: string - 状态筛选（可选）
start_date: string - 开始日期（可选）
end_date: string - 结束日期（可选）
page: int - 页码（默认1）
page_size: int - 每页数量（默认20）
```

**响应结构**：
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "total": 150,
    "page": 1,
    "page_size": 20,
    "logs": [
      {
        "id": 1001,
        "job_name": "fetch_daily_basic",
        "start_time": "2026-05-22 15:10:00",
        "end_time": "2026-05-22 15:12:30",
        "duration": 150.5,
        "status": "success",
        "success_count": 5000,
        "error_count": 0
      }
    ]
  }
}
```

---

## 6. 前端设计

### 6.1 股票详情页改造

**文件位置**：`frontend/src/pages/stock/detail/index.vue`

**页面布局**：
- 基本信息：代码、名称、行业、市场
- 今日行情：收盘价、涨跌幅、换手率、市盈率、市净率
- K线图表：时间范围选择 + 指标切换
- 统计指标：累计涨跌幅、最大涨幅/跌幅、平均成交量

**数据字段映射调整**：
- `history` → `kline`
- `changeRate` → `change_rate`
- 新增均线字段：`ma5`, `ma10`, `ma20`

**指标切换功能**：
```vue
<t-radio-group v-model="selectedIndicator">
  <t-radio-button value="ma">均线</t-radio-button>
  <t-radio-button value="macd">MACD</t-radio-button>
  <t-radio-button value="kdj">KDJ</t-radio-button>
  <t-radio-button value="rsi">RSI</t-radio-button>
  <t-radio-button value="boll">BOLL</t-radio-button>
</t-radio-group>
```

### 6.2 K线图组件改造

**文件位置**：`frontend/src/components/StockChart.vue`

**改造内容**：
- 接收后端计算的均线数据（不再前端计算）
- 支持显示指标副图（MACD/KDJ/RSI等）
- 成交量柱状图区域

**组件 Props**：
```typescript
interface Props {
  data: KlineItem[];           // K线数据（包含均线）
  indicators?: IndicatorItem[]; // 指标数据
  showIndicator?: boolean;     // 是否显示指标副图
  indicatorType?: string;      // 指标类型
  height?: string;             // 图表高度
}
```

### 6.3 任务日志页面（新建）

**文件位置**：`frontend/src/pages/system/logs/index.vue`

**页面功能**：
- 任务执行日志查询（支持筛选）
- 执行状态展示（成功/失败/运行中）
- 统计信息（今日执行次数、成功率、平均时长）
- 详细日志查看

**筛选条件**：
- 任务名称（下拉选择）
- 执行状态（下拉选择）
- 时间范围（日期选择器）

**路由配置**：
```typescript
// frontend/src/router/modules/system.ts
{
  path: 'logs',
  name: 'systemLogs',
  component: () => import('@/pages/system/logs/index.vue'),
  meta: {
    title: { zh_CN: '任务日志', en_US: 'Job Logs' }
  }
}
```

---

## 7. 技术依赖

### 7.1 后端依赖

**新增依赖包**：
```
talib==0.4.28          # 技术指标计算库（需要单独安装）
APScheduler==3.10.1    # 任务调度框架
pyyaml==6.0            # YAML配置解析
```

**talib 安装注意事项**：
- Windows: 需要先安装 TA-Lib C 语言库，再安装 Python 包
- Linux: `pip install TA-Lib`（需要先安装依赖库）
- 参考：https://mrjbq7.github.io/ta-lib/install.html

### 7.2 前端依赖

**已有依赖**（无需新增）：
- ECharts - 图表展示
- TDesign Vue Next - UI组件库
- Axios - API请求

---

## 8. 实施计划

### 8.1 开发阶段划分

**阶段一：数据库和基础设施（第1天）**
- 创建数据库表（cn_stock_daily_basic, cn_stock_indicators, cn_job_logs）
- 编写 Pydantic 数据模型
- 安装 talib 依赖

**阶段二：数据获取和计算服务（第2-3天）**
- 开发 fetch_daily_basic 任务脚本
- 开发 indicator.py 计算服务
- 测试指标计算逻辑

**阶段三：任务调度系统（第4天）**
- 配置 APScheduler
- 实现任务基类（日志记录）
- 编写任务配置文件

**阶段四：API接口开发（第5天）**
- 修改股票详情接口
- 开发基本面数据接口
- 开发技术指标接口
- 开发任务日志接口

**阶段五：前端页面开发（第6天）**
- 改造股票详情页
- 改造K线图组件
- 开发任务日志页面

**阶段六：测试和调试（第7天）**
- 端到端功能测试
- 性能优化
- Bug修复

### 8.2 验收标准

**功能验收**：
- ✓ K线图正常显示，包含均线数据
- ✓ 换手率数据完整（不再为 NULL）
- ✓ 技术指标可查询和展示
- ✓ 定时任务按时执行并记录日志
- ✓ 任务日志页面可查询和筛选

**性能验收**：
- ✓ 指标计算完成时间 < 5分钟（5000只股票）
- ✓ API响应时间 < 500ms
- ✓ 前端页面加载时间 < 2s

---

## 9. 风险和注意事项

### 9.1 技术风险

**talib 安装风险**：
- Windows环境下talib安装较复杂
- 解决方案：提供详细的安装指南，或使用预编译wheel文件

**API频率限制风险**：
- Tushare接口有积分限制
- 解决方案：合理设置请求间隔，使用缓存机制

**数据一致性风险**：
- 盘中数据和收盘数据可能不一致
- 解决方案：明确数据用途，盘中用于监控，收盘用于分析

### 9.2 业务风险

**历史数据缺失风险**：
- 新建表可能缺少历史数据
- 解决方案：提供历史数据回补脚本

**指标计算错误风险**：
- talib计算结果可能与前端不一致
- 解决方案：参考 `E:\my-stock` 项目的成熟实现

---

## 10. 后续扩展方向

### 10.1 指标扩展
- 添加更多技术指标（BIAS, DMI, Supertrend等）
- 支持自定义指标计算参数

### 10.2 功能扩展
- 实时指标监控（盘中推送）
- 指标选股功能（基于指标筛选股票）
- 指标回测功能（验证指标策略）

### 10.3 性能优化
- 指标计算并行化
- 数据分表存储（按年份）
- 缓存机制优化

---

## 附录

### A. 参考资料

- Tushare Pro API文档：https://tushare.pro/document/2?doc_id=32
- TA-Lib Python文档：https://mrjbq7.github.io/ta-lib/
- APScheduler文档：https://apscheduler.readthedocs.io/
- E:\my-stock 项目代码：`E:\my-stock\instock\core\indicator\calculate_indicator.py`

### B. 数据字段对照表

| Tushare字段 | 数据库字段 | 说明 |
|------------|-----------|------|
| turnover_rate | turnover_rate | 换手率（%） |
| pe | pe | 市盈率 |
| pe_ttm | pe_ttm | 市盈率TTM |
| pb | pb | 市净率 |
| total_mv | total_mv | 总市值（万元） |
| circ_mv | circ_mv | 流通市值（万元） |

### C. 技术指标计算参数

| 指标 | 参数 | 默认值 |
|-----|------|--------|
| MA | timeperiod | 5/10/20/60 |
| MACD | fastperiod, slowperiod, signalperiod | 12, 26, 9 |
| KDJ | fastk_period, slowk_period, slowd_period | 9, 5, 5 |
| RSI | timeperiod | 6/12/14/24 |
| BOLL | timeperiod, nbdevup, nbdevdn | 20, 2, 2 |

---

**文档结束**