/**
 * 股票技术指标配置字典
 * 定义所有支持的技术指标的字段、颜色、图表类型等元信息
 */

/** 单个字段配置 */
export interface FieldConfig {
  /** 字段 key，与后端 IndicatorItem schema 字段名一致 */
  key: string;
  /** 字段中文名 */
  name: string;
  /** 线条颜色，null 表示自动着色（如红绿柱、散点） */
  color: string | null;
  /** 图表类型：line-折线, bar-柱状, area-面积, scatter-散点 */
  type: 'line' | 'bar' | 'area' | 'scatter';
  /** 是否默认可见，默认 true */
  visible?: boolean;
}

/** 指标配置 */
export interface IndicatorConfig {
  /** 指标 key，与后端 IndicatorItem 字段名一致 */
  key: string;
  /** 指标中文名 */
  name: string;
  /** 分类：overlay-主图叠加, subchart-副图 */
  category: 'overlay' | 'subchart';
  /** 副图图表类型：bar_line-柱线混合, line-折线, bar-柱状 */
  chartType: 'bar_line' | 'line' | 'bar' | 'band' | 'scatter' | 'mixed';
  /** 字段列表 */
  fields: FieldConfig[];
  /** 指标说明 */
  description: string;
}

// ============================================================
// 主图叠加指标
// ============================================================

export const OVERLAY_INDICATORS: IndicatorConfig[] = [
  {
    key: 'boll',
    name: 'BOLL',
    category: 'overlay',
    chartType: 'line',
    fields: [
      { key: 'boll_ub', name: '上轨', color: '#faad14', type: 'line' },
      { key: 'boll', name: '中轨', color: '#1890ff', type: 'line' },
      { key: 'boll_lb', name: '下轨', color: '#faad14', type: 'line' },
    ],
    description: '布林带，衡量价格波动区间',
  },
  {
    key: 'sar',
    name: 'SAR',
    category: 'overlay',
    chartType: 'scatter',
    fields: [
      { key: 'sar', name: 'SAR', color: null, type: 'scatter' },
    ],
    description: '抛物线指标，判断趋势反转点位',
  },
  {
    key: 'ene',
    name: 'ENE',
    category: 'overlay',
    chartType: 'line',
    fields: [
      { key: 'ene_ue', name: '上轨', color: '#faad14', type: 'line' },
      { key: 'ene', name: '中轨', color: '#1890ff', type: 'line' },
      { key: 'ene_le', name: '下轨', color: '#faad14', type: 'line' },
    ],
    description: '轨道线指标，判断价格通道',
  },
];

// ============================================================
// 副图指标
// ============================================================

export const SUBCHART_INDICATORS: IndicatorConfig[] = [
  // ---- 趋势类 ----
  {
    key: 'macd',
    name: 'MACD',
    category: 'subchart',
    chartType: 'bar_line',
    fields: [
      { key: 'macd', name: 'DIF', color: '#1890ff', type: 'line' },
      { key: 'macds', name: 'DEA', color: '#f5222d', type: 'line' },
      { key: 'macdh', name: 'MACD柱', color: null, type: 'bar' },
    ],
    description: '指数平滑异同移动平均线，判断趋势方向与强度',
  },
  {
    key: 'ppo',
    name: 'PPO',
    category: 'subchart',
    chartType: 'bar_line',
    fields: [
      { key: 'ppo', name: 'PPO', color: '#1890ff', type: 'line' },
      { key: 'ppo_signal', name: '信号线', color: '#f5222d', type: 'line' },
      { key: 'ppo_hist', name: '柱状', color: null, type: 'bar' },
    ],
    description: '价格震荡百分比指标，MACD 的百分比版本',
  },
  {
    key: 'dma',
    name: 'DMA',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'dma', name: 'DMA', color: '#1890ff', type: 'line' },
      { key: 'dma_ma', name: 'AMA', color: '#f5222d', type: 'line' },
    ],
    description: '平行线差指标，判断中长期趋势',
  },
  {
    key: 'trix',
    name: 'TRIX',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'trix', name: 'TRIX', color: '#1890ff', type: 'line' },
      { key: 'trix_ma', name: 'MATRIX', color: '#f5222d', type: 'line' },
    ],
    description: '三重指数平滑移动平均变化率',
  },
  {
    key: 'tema',
    name: 'TEMA',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'tema', name: 'TEMA', color: '#1890ff', type: 'line' },
    ],
    description: '三重指数平滑移动平均线',
  },
  {
    key: 'supertrend',
    name: 'SUPERTREND',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'supertrend_ub', name: '上轨', color: '#f5222d', type: 'line' },
      { key: 'supertrend', name: 'SUPERTREND', color: '#52c41a', type: 'line' },
      { key: 'supertrend_lb', name: '下轨', color: '#52c41a', type: 'line' },
    ],
    description: '超级趋势指标，判断趋势方向',
  },
  {
    key: 'dpo',
    name: 'DPO',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'dpo', name: 'DPO', color: '#1890ff', type: 'line' },
      { key: 'dpo_ma', name: 'MADPO', color: '#f5222d', type: 'line' },
    ],
    description: '去趋势价格振荡器，消除趋势影响识别周期',
  },

  // ---- 震荡类 ----
  {
    key: 'kdj',
    name: 'KDJ',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'kdjk', name: 'K', color: '#1890ff', type: 'line' },
      { key: 'kdjd', name: 'D', color: '#f5222d', type: 'line' },
      { key: 'kdjj', name: 'J', color: '#52c41a', type: 'line' },
    ],
    description: '随机指标，判断超买超卖',
  },
  {
    key: 'wr',
    name: 'W&R',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'wr_6', name: 'W&R(6)', color: '#1890ff', type: 'line' },
      { key: 'wr_10', name: 'W&R(10)', color: '#f5222d', type: 'line' },
      { key: 'wr_14', name: 'W&R(14)', color: '#52c41a', type: 'line' },
    ],
    description: '威廉指标，判断超买超卖',
  },
  {
    key: 'rsi',
    name: 'RSI',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'rsi_6', name: 'RSI(6)', color: '#1890ff', type: 'line' },
      { key: 'rsi_12', name: 'RSI(12)', color: '#f5222d', type: 'line' },
      { key: 'rsi', name: 'RSI(14)', color: '#52c41a', type: 'line' },
      { key: 'rsi_24', name: 'RSI(24)', color: '#722ed1', type: 'line' },
    ],
    description: '相对强弱指标，判断超买超卖与趋势强度',
  },
  {
    key: 'stochrsi',
    name: 'StochRSI',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'stochrsi_k', name: 'K', color: '#1890ff', type: 'line' },
      { key: 'stochrsi_d', name: 'D', color: '#f5222d', type: 'line' },
    ],
    description: '随机相对强弱指标，RSI 的随机化版本',
  },
  {
    key: 'cci',
    name: 'CCI',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'cci', name: 'CCI(14)', color: '#1890ff', type: 'line' },
      { key: 'cci_84', name: 'CCI(84)', color: '#f5222d', type: 'line' },
    ],
    description: '顺势指标，判断价格偏离程度',
  },
  {
    key: 'bias',
    name: 'BIAS',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'bias_6', name: 'BIAS(6)', color: '#1890ff', type: 'line' },
      { key: 'bias_12', name: 'BIAS(12)', color: '#f5222d', type: 'line' },
      { key: 'bias_24', name: 'BIAS(24)', color: '#52c41a', type: 'line' },
    ],
    description: '乖离率指标，衡量价格偏离均线的程度',
  },
  {
    key: 'psy',
    name: 'PSY',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'psy', name: 'PSY', color: '#1890ff', type: 'line' },
      { key: 'psy_ma', name: 'PSYMA', color: '#f5222d', type: 'line' },
    ],
    description: '心理线指标，衡量市场情绪',
  },
  {
    key: 'rvi',
    name: 'RVI',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'rvi', name: 'RVI', color: '#1890ff', type: 'line' },
      { key: 'rvi_signal', name: '信号线', color: '#f5222d', type: 'line' },
    ],
    description: '相对活力指数，衡量市场活力',
  },
  {
    key: 'wt',
    name: 'WT',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'wt1', name: 'WT1', color: '#1890ff', type: 'line' },
      { key: 'wt2', name: 'WT2', color: '#f5222d', type: 'line' },
    ],
    description: '波动跟踪指标',
  },
  {
    key: 'roc',
    name: 'ROC',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'roc', name: 'ROC', color: '#1890ff', type: 'line' },
      { key: 'roc_ma', name: 'ROCMA', color: '#f5222d', type: 'line' },
      { key: 'roc_ema', name: 'ROCEMA', color: '#52c41a', type: 'line' },
    ],
    description: '变动速率指标，衡量价格变化速度',
  },

  // ---- 能量/成交量类 ----
  {
    key: 'cr',
    name: 'CR',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'cr', name: 'CR', color: '#1890ff', type: 'line' },
      { key: 'cr_ma1', name: 'MA1', color: '#f5222d', type: 'line' },
      { key: 'cr_ma2', name: 'MA2', color: '#52c41a', type: 'line' },
      { key: 'cr_ma3', name: 'MA3', color: '#722ed1', type: 'line' },
    ],
    description: '能量指标，衡量多空双方力量',
  },
  {
    key: 'vr',
    name: 'VR',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'vr', name: 'VR', color: '#1890ff', type: 'line' },
      { key: 'vr_ma', name: 'VRMA', color: '#f5222d', type: 'line' },
    ],
    description: '容量比率指标，衡量成交量变化',
  },
  {
    key: 'obv',
    name: 'OBV',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'obv', name: 'OBV', color: '#1890ff', type: 'line' },
    ],
    description: '能量潮指标，基于成交量衡量资金流向',
  },
  {
    key: 'brar',
    name: 'BRAR',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'br', name: 'BR', color: '#1890ff', type: 'line' },
      { key: 'ar', name: 'AR', color: '#f5222d', type: 'line' },
    ],
    description: 'BRAR 人气意愿指标，衡量市场人气',
  },
  {
    key: 'emv',
    name: 'EMV',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'emv', name: 'EMV', color: '#1890ff', type: 'line' },
      { key: 'emv_ma', name: 'EMVMA', color: '#f5222d', type: 'line' },
    ],
    description: '简易波动指标，结合价量分析',
  },
  {
    key: 'mfi',
    name: 'MFI',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'mfi', name: 'MFI', color: '#1890ff', type: 'line' },
      { key: 'mfi_ma', name: 'MFIMA', color: '#f5222d', type: 'line' },
    ],
    description: '资金流量指标，RSI 的成交量加权版本',
  },
  {
    key: 'vwma',
    name: 'VWMA',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'vwma', name: 'VWMA', color: '#1890ff', type: 'line' },
      { key: 'mvwma', name: 'MVWMA', color: '#f5222d', type: 'line' },
    ],
    description: '成交量加权移动平均线',
  },
  {
    key: 'fi',
    name: 'FI',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'force_2', name: 'FI(2)', color: '#1890ff', type: 'line' },
      { key: 'force_13', name: 'FI(13)', color: '#f5222d', type: 'line' },
    ],
    description: '力度指标，衡量价格与成交量的综合力量',
  },

  // ---- 波动/通道类 ----
  {
    key: 'atr',
    name: 'ATR',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'atr', name: 'ATR', color: '#1890ff', type: 'line' },
    ],
    description: '真实波动幅度，衡量市场波动性',
  },
  {
    key: 'vhf',
    name: 'VHF',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'vhf', name: 'VHF', color: '#1890ff', type: 'line' },
    ],
    description: '垂直水平过滤指标，判断趋势或盘整',
  },

  // ---- 趋势方向类 ----
  {
    key: 'dmi',
    name: 'DMI',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'pdi', name: '+DI', color: '#f5222d', type: 'line' },
      { key: 'mdi', name: '-DI', color: '#52c41a', type: 'line' },
      { key: 'dx', name: 'DX', color: '#1890ff', type: 'line' },
      { key: 'adx', name: 'ADX', color: '#722ed1', type: 'line' },
      { key: 'adxr', name: 'ADXR', color: '#13c2c2', type: 'line' },
    ],
    description: '动向指标，判断趋势方向与强度',
  },

  // ---- 副图版 BOLL / ENE ----
  {
    key: 'boll_sub',
    name: 'BOLL(副图)',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'boll_ub', name: '上轨', color: '#faad14', type: 'line' },
      { key: 'boll', name: '中轨', color: '#1890ff', type: 'line' },
      { key: 'boll_lb', name: '下轨', color: '#faad14', type: 'line' },
    ],
    description: '布林带（副图显示）',
  },
  {
    key: 'ene_sub',
    name: 'ENE(副图)',
    category: 'subchart',
    chartType: 'line',
    fields: [
      { key: 'ene_ue', name: '上轨', color: '#faad14', type: 'line' },
      { key: 'ene', name: '中轨', color: '#1890ff', type: 'line' },
      { key: 'ene_le', name: '下轨', color: '#faad14', type: 'line' },
    ],
    description: '轨道线指标（副图显示）',
  },
];

// ============================================================
// 辅助函数
// ============================================================

/** 所有指标合集 */
export const ALL_INDICATORS: IndicatorConfig[] = [...OVERLAY_INDICATORS, ...SUBCHART_INDICATORS];

/**
 * 根据 key 获取副图指标配置
 * @param key 指标 key（如 'macd', 'kdj' 等）
 * @returns 指标配置，未找到返回 undefined
 */
export function getSubchartConfig(key: string): IndicatorConfig | undefined {
  return SUBCHART_INDICATORS.find((item) => item.key === key);
}

/**
 * 根据 key 获取任意指标配置（主图 + 副图）
 * @param key 指标 key
 * @returns 指标配置，未找到返回 undefined
 */
export function getIndicatorConfig(key: string): IndicatorConfig | undefined {
  return ALL_INDICATORS.find((item) => item.key === key);
}
