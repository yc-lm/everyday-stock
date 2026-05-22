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