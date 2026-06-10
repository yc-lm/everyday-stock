# 指标展示子项目设计文档

> 子项目 1/6 · 全量对标 my-stock 指标分析功能
> 状态：待审核
> 日期：2026-06-10

## 1. 概述

在股票详情页实现完整的技术指标展示功能，对齐 my-stock 的 32 种指标（~75 个字段）。采用 Tab 切换副图模式，主图支持 BOLL/SAR/ENE 叠加。

### 范围

- 后端扩展指标计算（25→75 字段）
- 新增独立指标 API 端点
- 前端图表组件重构（K 线主图 + 成交量 + 副图 Tab 切换）
- 指标配置字典（配置驱动渲染）

### 不包含

- 买卖信号检测（子项目 2）
- K 线形态识别（子项目 3）
- 交易策略（子项目 4）
- 策略回测（子项目 5）
- 筹码分布 CYQ（子项目 6）

## 2. 后端指标扩展

### 2.1 新增字段

在 `cn_stock_indicators` 表基础上新增约 50 个字段（`StockIndicator` model，均为 `Float nullable`）：

| 指标 | 新增字段 | 说明 |
|------|---------|------|
| MA | ma50, ma200 | 现有 ma5/10/20/60 已有 |
| WR | wr_14 | 现有 wr_6/10 已有 |
| CCI | cci_84 | 现有 cci 已有 |
| DMI | pdi, mdi, dx, adx, adxr | 全部新增 |
| CR | cr, cr_ma1, cr_ma2, cr_ma3 | 全部新增 |
| VR | vr, vr_ma | 全部新增 |
| ROC | roc, roc_ma, roc_ema | 全部新增 |
| DMA | dma, dma_ma | 全部新增 |
| TRIX | trix, trix_ma | 全部新增 |
| TEMA | tema | 新增 |
| SAR | sar | 新增 |
| PSY | psy, psy_ma | 全部新增 |
| BRAR | br, ar | 全部新增 |
| EMV | emv, emv_ma | 全部新增 |
| BIAS | bias_6, bias_12, bias_24 | 全部新增 |
| MFI | mfi, mfi_ma | 全部新增 |
| VWMA | vwma, mvwma | 全部新增 |
| PPO | ppo, ppo_signal, ppo_hist | 全部新增 |
| WT | wt1, wt2 | 全部新增 |
| Supertrend | supertrend_ub, supertrend, supertrend_lb | 全部新增 |
| DPO | dpo, dpo_ma | 全部新增 |
| VHF | vhf | 新增 |
| RVI | rvi, rvi_signal | 全部新增 |
| FI | fi, force_2, force_13 | 全部新增 |
| ENE | ene_ue, ene, ene_le | 全部新增 |
| STOCHRSI | stochrsi_k, stochrsi_d | 全部新增 |

### 2.2 计算逻辑

扩展 `IndicatorService.calculate_indicators(db, trade_date)`：

- 保持现有逐股查询 120 天历史数据的逻辑不变
- 在现有 talib 计算之后追加新增指标的计算
- DMI、STOCHRSI 等指标使用自定义实现（与 my-stock 一致，匹配通达信/同花顺结果）
- 所有 NaN/Inf 值替换为 0.0

### 2.3 数据库迁移

- `backend/app/models/stock.py` 中 `StockIndicator` 新增列
- 提供 `ALTER TABLE` 脚本或 Alembic 迁移

## 3. API 端点设计

### 3.1 新增：`GET /api/stock/indicators/{code}/`

**请求参数**：

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| days | int | 120 | 返回天数 |
| indicators | string | 空(全部) | 指定指标类别，逗号分隔 |

**响应结构**：

```json
{
  "code": "000001",
  "name": "平安银行",
  "kline": [
    {
      "date": "2026-06-10",
      "open": 12.5, "high": 13.0, "low": 12.3, "close": 12.8,
      "volume": 500000, "change_rate": 1.2,
      "ma5": 12.6, "ma10": 12.4, "ma20": 12.2, "ma50": 12.0, "ma200": 11.8,
      "boll_ub": 13.1, "boll": 12.8, "boll_lb": 12.5,
      "sar": 12.7,
      "ene_ue": 13.2, "ene": 12.8, "ene_le": 12.4
    }
  ],
  "indicators": [
    {
      "date": "2026-06-10",
      "macd": 0.05, "macds": 0.03, "macdh": 0.02,
      "kdjk": 75.2, "kdjd": 68.1, "kdjj": 89.4,
      "rsi_6": 65.3, "rsi_12": 58.7, "rsi_14": 60.1, "rsi_24": 55.2,
      "...": "..."
    }
  ]
}
```

- `kline`：只含 OHLCV + 主图叠加类指标（MA/BOLL/SAR/ENE），数据来自 `cn_stock_spot` JOIN `cn_stock_indicators`
- `indicators`：所有副图指标数据，来自 `cn_stock_indicators`
- 当 `indicators` 参数非空时只返回指定类别字段，减少传输量

### 3.2 修改：`GET /api/stock/detail/{code}/`

- `kline` 数组中增加 `ma50`、`ma200` 字段
- 其余不变，不影响列表页和仪表盘

## 4. 前端图表组件重构

### 4.1 组件拆分

```
StockChart.vue (容器组件)
├── KlineMainChart.vue      # K线主图 + MA/BOLL/SAR/ENE 叠加
├── VolumeChart.vue          # 成交量柱状图
└── IndicatorSubChart.vue    # 副图指标（Tab 切换）
```

### 4.2 StockChart.vue（容器）

- ECharts 单实例多 grid 方案，性能优于多实例
- 维护状态：`currentOverlay`（主图叠加指标）、`currentTab`（当前副图）
- 三个子组件通过 props 接收数据和配置，通过 emit 通知交互事件
- 共享 `dataZoom` 实现联动缩放

### 4.3 KlineMainChart.vue（K 线主图）

- 渲染 K 线蜡烛图
- 固定叠加：MA5/MA10/MA20（始终显示）
- 可切换叠加：MA50、MA200、BOLL（ub/b/lb）、SAR（散点）、ENE（ue/e/le）
- 叠加切换通过顶部按钮组控制（可多选 toggle）

### 4.4 VolumeChart.vue（成交量）

- 与现有逻辑相同，保持不变
- 叠加 vol_5 / vol_10 均线

### 4.5 IndicatorSubChart.vue（副图面板）

- 31 个指标分类 Tab
- 每次只渲染当前 Tab 对应的副图内容
- 根据配置字典自动生成 ECharts series

渲染类型：

| 渲染类型 | 指标 | 说明 |
|---------|------|------|
| 线型 | KDJ(K/D/J)、RSI(6/12/24)、WR(6/10/14) | 多条折线 |
| 柱状+线型 | MACD(DIF/DEA线+柱状图)、PPO | 红绿柱+折线 |
| 带型 | BOLL(ub/b/lb)、Supertrend、ENE | 上轨/中轨/下轨区域填充 |
| 散点 | SAR | 翻红翻绿圆点 |
| 混合 | CR(+3条MA)、DMI(PDI/MDI+ADX/ADXR) | 组合展示 |

- 每个副图下方显示指标说明

### 4.6 图表布局

```
┌──────────────────────────────┐  grid1: 70%
│  [MA50][MA200][BOLL][SAR][ENE]│  ← 叠加开关
│        K线主图区域            │
├──────────────────────────────┤  grid2: 15%
│        成交量                │
├──────────────────────────────┤  grid3: 15%
│  [MACD][KDJ][RSI][BOLL]...   │  ← Tab 切换
│        当前指标副图           │
├──────────────────────────────┤
│  ═══════ dataZoom ═══════    │  联动缩放
└──────────────────────────────┘
```

### 4.7 数据加载流程

```
进入详情页
  ├── getStockDetail(code, days)      → kline 数据（含主图指标）
  └── getStockIndicators(code, days)  → 副图指标数据
      ↓ 并行加载
  StockChart 容器合并分发
      ├── KlineMainChart ← kline + overlay config
      ├── VolumeChart    ← kline.volume
      └── IndicatorSubChart ← indicators + 当前 tab config
```

切换 Tab 时纯前端操作，不触发网络请求。

## 5. 指标配置字典

新建 `frontend/src/config/indicators.ts`，配置驱动渲染。

### 5.1 类型定义

```typescript
interface IndicatorConfig {
  key: string                              // 唯一标识
  name: string                             // 显示名称
  category: 'overlay' | 'subchart'         // 主图叠加 or 副图
  chartType: 'line' | 'bar_line' | 'band' | 'scatter' | 'mixed'
  fields: FieldConfig[]                    // 字段列表
  description: string                      // 指标说明
}

interface FieldConfig {
  key: string                              // 数据字段名
  name: string                             // 图例名称
  color: string                            // 颜色（null 表示自动着色）
  type: 'line' | 'bar' | 'area' | 'scatter'
  visible?: boolean                        // 默认是否显示
}
```

### 5.2 配置数量

- 副图指标：31 个配置项（对应 31 个 Tab）
- 主图叠加：3 个配置项（BOLL、SAR、ENE）

### 5.3 设计要点

- 配置驱动渲染：IndicatorSubChart 根据当前 Tab 的 key 查找配置，自动生成 ECharts series
- 新增指标零代码：未来新增指标只需在配置表中加一条 + 后端加计算字段
- 颜色统一使用 TDesign 色板

## 6. 前端文件变更清单

| 文件 | 变更 |
|------|------|
| `frontend/src/api/stock.ts` | 新增 `getStockIndicators`、扩展 `KlineItem` 类型 |
| `frontend/src/config/indicators.ts` | 新建：指标配置字典 |
| `frontend/src/components/StockChart.vue` | 重构为容器组件 |
| `frontend/src/components/chart/KlineMainChart.vue` | 新建：K 线主图 |
| `frontend/src/components/chart/VolumeChart.vue` | 新建：成交量图 |
| `frontend/src/components/chart/IndicatorSubChart.vue` | 新建：副图指标 |
| `frontend/src/pages/stock/detail/index.vue` | 改造：新增数据加载、天数选项 |
| `frontend/src/store/modules/stock.ts` | 扩展 `StockDetail` 类型 |

## 7. 错误处理与边界情况

### 后端

- `cn_stock_indicators` 无数据时，API 返回空 `indicators` 数组 + `kline` 正常返回
- 部分字段为 null（新股上市天数不足）时，前端 ECharts 自动跳过 null 点
- talib 计算中 NaN/Inf 统一替换为 0.0

### 前端

- 指标数据加载中显示 Loading 状态
- Tab 切换使用 ECharts `setOption` 增量更新，无闪烁
- 监听 resize 事件，调用 `chart.resize()`

### 性能

- 120 天 × 75 字段 ≈ 50-80KB JSON，可接受
- 两个并行请求，总耗时取决于较慢者
- Tab 切换纯前端操作，零网络请求
