import { defineStore } from 'pinia';
import { getDashboard, getStockList, getStockDetail, getStockBasic, type StockListParams } from '@/api/stock';

// Types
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
}

export interface StockFilters {
  date: string;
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

// Store definition
export const useStockStore = defineStore('stock', {
  state: () => ({
    dashboard: null as DashboardData | null,
    stockList: [] as StockItem[],
    stockDetail: null as StockDetail | null,
    total: 0,
    page: 1,
    pageSize: 20,
    filters: {
      date: new Date().toISOString().split('T')[0],
    } as StockFilters,
    loading: false,
    industries: [] as string[],
    markets: [] as string[],
  }),

  getters: {
    hasMore: (state) => state.stockList.length < state.total,
  },

  actions: {
    async fetchDashboard() {
      this.loading = true;
      try {
        this.dashboard = await getDashboard() as DashboardData;
      } catch (error) {
        console.error('Failed to fetch dashboard:', error);
        throw error;
      } finally {
        this.loading = false;
      }
    },

    async fetchStockList() {
      this.loading = true;
      try {
        const params: StockListParams = {
          ...this.filters,
          page: this.page,
          page_size: this.pageSize,
        };
        const response = await getStockList(params) as { list: StockItem[]; total: number };
        this.stockList = response.list || [];
        this.total = response.total || 0;
      } catch (error) {
        console.error('Failed to fetch stock list:', error);
        throw error;
      } finally {
        this.loading = false;
      }
    },

    async fetchStockDetail(code: string, days?: number) {
      this.loading = true;
      try {
        this.stockDetail = await getStockDetail(code, days) as StockDetail;
      } catch (error) {
        console.error('Failed to fetch stock detail:', error);
        throw error;
      } finally {
        this.loading = false;
      }
    },

    async fetchStockBasic() {
      try {
        const response = await getStockBasic() as { industries: string[]; markets: string[] };
        this.industries = response.industries || [];
        this.markets = response.markets || [];
      } catch (error) {
        console.error('Failed to fetch stock basic:', error);
        throw error;
      }
    },

    setFilters(filters: Partial<StockFilters>) {
      this.filters = { ...this.filters, ...filters };
      this.page = 1; // Reset to first page when filters change
    },

    setPage(page: number) {
      this.page = page;
    },

    setPageSize(size: number) {
      this.pageSize = size;
      this.page = 1; // Reset to first page when page size changes
    },

    resetFilters() {
      this.filters = {
        date: new Date().toISOString().split('T')[0],
      };
      this.page = 1;
    },
  },
});