import { request } from '@/utils/request';

export interface CalendarSyncRequest {
  start_year: number;
  end_year: number;
}

export interface CalendarStats {
  year: number;
  exchange: string;
  total_days: number;
  trade_days: number;
  holiday_days: number;
}

export interface TradeCalendarData {
  date: string;
  exchange: string;
  is_open: number;
  pretrade_date?: string;
}

// 同步交易日历
export function syncCalendar(data: CalendarSyncRequest, exchange = 'SSE') {
  return request.post<{
    success: boolean;
    synced_count: number;
    year_range: string;
    total_count?: number;
    error?: string;
  }>({
    url: `/calendar/sync?exchange=${exchange}`,
    data,
  });
}

// 获取交易日历统计
export function getCalendarStats() {
  return request.get<{
    total: number;
    list: CalendarStats[];
  }>({
    url: '/calendar/stats',
  });
}

// 获取交易日历列表
export function getCalendarList(year?: number, exchange = 'SSE') {
  return request.get<{
    total: number;
    list: TradeCalendarData[];
  }>({
    url: `/calendar/list?year=${year || ''}&exchange=${exchange}`,
  });
}

// 检查某个日期是否为交易日
export function checkTradeDate(checkDate: string, exchange = 'SSE') {
  return request.get<{
    date: string;
    is_trade_day: boolean | null;
    status: string;
  }>({
    url: `/calendar/check/${checkDate}?exchange=${exchange}`,
  });
}