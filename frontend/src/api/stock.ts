import request from './request';

export interface DashboardData {
  total_stocks: number;
  up_count: number;
  down_count: number;
  avg_change_rate: number;
  top_gainers: StockItem[];
  top_losers: StockItem[];
}

export interface StockItem {
  code: string;
  name: string;
  date: string;
  close: number;
  change_rate: number;
  change_amount: number;
  volume: number;
  turnover: number;
  amplitude: number;
  turnoverrate: number;
  pe_ratio: number | null;
  industry?: string;
  market?: string;
}

export interface StockDetail {
  basic: {
    code: string;
    name: string;
    industry: string;
    market: string;
  };
  today?: {
    date: string;
    code: string;
    name?: string;
    close: number;
    changeRate: number;
    changeAmount: number;
    volume: number;
    turnover: number;
    amplitude: number;
    turnoverrate: number;
    open?: number;
    high?: number;
    low?: number;
    preClose?: number;
  };
  kline: KlineItem[];
  stats: {
    avg_volume: number;
    avg_turnoverrate: number;
    max_change_rate: number;
    min_change_rate: number;
    total_change_rate: number;
  };
}

export interface KlineItem {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  turnover?: number;
  change_rate: number;
  change_amount: number;
  amplitude?: number;
  turnoverrate?: number;
  ma5?: number;
  ma10?: number;
  ma20?: number;
  ma50?: number;
  ma200?: number;
  boll_ub?: number;
  boll?: number;
  boll_lb?: number;
  sar?: number;
  ene_ue?: number;
  ene?: number;
  ene_le?: number;
}

export function getDashboard() {
  return request.get<DashboardData>('/api/stock/dashboard/');
}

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

export interface StockListResponse {
  list: StockItem[];
  total: number;
}

export function getStockList(params: StockListParams) {
  return request.get<StockListResponse>('/api/stock/list/', { params });
}

export function getStockDetail(code: string, days?: number) {
  return request.get<StockDetail>(`/api/stock/detail/${code}/`, { params: { days: days || 30 } });
}

export interface StockBasicResponse {
  industries: string[];
  markets: string[];
}

export function getStockBasic(params?: { industry?: string; market?: string }) {
  return request.get<StockBasicResponse>('/api/stock/basic/', { params });
}

export interface IndicatorItem {
  date: string;
  ma5?: number;
  ma10?: number;
  ma20?: number;
  ma50?: number;
  ma60?: number;
  ma200?: number;
  macd?: number;
  macds?: number;
  macdh?: number;
  kdjk?: number;
  kdjd?: number;
  kdjj?: number;
  rsi_6?: number;
  rsi_12?: number;
  rsi?: number;
  rsi_24?: number;
  boll_ub?: number;
  boll?: number;
  boll_lb?: number;
  wr_6?: number;
  wr_10?: number;
  wr_14?: number;
  cci?: number;
  cci_84?: number;
  atr?: number;
  obv?: number;
  vol_5?: number;
  vol_10?: number;
  pdi?: number;
  mdi?: number;
  dx?: number;
  adx?: number;
  adxr?: number;
  cr?: number;
  cr_ma1?: number;
  cr_ma2?: number;
  cr_ma3?: number;
  vr?: number;
  vr_ma?: number;
  roc?: number;
  roc_ma?: number;
  roc_ema?: number;
  dma?: number;
  dma_ma?: number;
  trix?: number;
  trix_ma?: number;
  tema?: number;
  sar?: number;
  psy?: number;
  psy_ma?: number;
  br?: number;
  ar?: number;
  emv?: number;
  emv_ma?: number;
  bias_6?: number;
  bias_12?: number;
  bias_24?: number;
  mfi?: number;
  mfi_ma?: number;
  vwma?: number;
  mvwma?: number;
  ppo?: number;
  ppo_signal?: number;
  ppo_hist?: number;
  wt1?: number;
  wt2?: number;
  supertrend_ub?: number;
  supertrend?: number;
  supertrend_lb?: number;
  dpo?: number;
  dpo_ma?: number;
  vhf?: number;
  rvi?: number;
  rvi_signal?: number;
  fi?: number;
  force_2?: number;
  force_13?: number;
  ene_ue?: number;
  ene?: number;
  ene_le?: number;
  stochrsi_k?: number;
  stochrsi_d?: number;
}

export interface StockIndicatorsData {
  code: string;
  name: string;
  kline: KlineItem[];
  indicators: IndicatorItem[];
}

export function getStockIndicators(code: string, days: number = 120) {
  return request.get<StockIndicatorsData>(`/api/stock/indicators/${code}/`, { params: { days } });
}

// ===== 相似K线 =====

export interface MatchKline {
  date?: string;
  open?: number;
  high?: number;
  low?: number;
  close?: number;
  volume?: number;
}

export interface SimilarMatch {
  code: string;
  name: string;
  end_date?: string;
  similarity: number;
  kline: MatchKline[];
  return_5d: number;
}

export interface ForecastStat {
  avg_return: number;
  win_rate: number;
  sample_count: number;
  distribution: { min: number; p25: number; median: number; p75: number; max: number };
}

export interface QueryInfo {
  code: string;
  name: string;
  end_date?: string;
  window: number;
  latest_close?: number;
  kline: MatchKline[];
}

export interface SimilarityResult {
  query: QueryInfo;
  forecast_path: number[];
  forecast: ForecastStat;
  sample_count: number;
  matches: SimilarMatch[];
}

export interface SimilarKlineParams {
  window?: number;
  top_k?: number;
  sample_size?: number;
  include_volume?: boolean;
}

export function getSimilarKlines(code: string, params: SimilarKlineParams = {}) {
  return request.get<SimilarityResult>(`/api/stock/similar/${code}/`, { params });
}

// 股票基础信息列表（后端 /api/stock/basic/ 返回 StockBasicModel 列表，
// 用于相似K线页的下拉选项）
export interface StockBasicItem {
  code: string;
  name: string;
  industry?: string;
  market?: string;
}

export function getStockBasicList() {
  return request.get<StockBasicItem[]>('/api/stock/basic/');
}
