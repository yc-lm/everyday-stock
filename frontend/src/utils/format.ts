/**
 * 全局格式化工具函数
 */

/**
 * 格式化数字，处理 undefined/null
 * @param value 数字值
 * @param decimals 小数位数
 * @param defaultValue 默认值
 * @returns 格式化后的字符串
 */
export function formatNumber(value: number | undefined | null, decimals: number = 2, defaultValue: string = '-'): string {
  if (value === undefined || value === null || isNaN(value)) {
    return defaultValue;
  }
  return value.toFixed(decimals);
}

/**
 * 格式化百分比
 * @param value 数值
 * @param decimals 小数位数
 * @returns 格式化后的百分比字符串
 */
export function formatPercent(value: number | undefined | null, decimals: number = 2): string {
  return `${formatNumber(value, decimals)}%`;
}

/**
 * 格式化大数字（成交量、成交额）
 * @param value 数值
 * @returns 格式化后的字符串（亿/万）
 */
export function formatBigNumber(value: number | undefined | null): string {
  if (!value) return '0';
  if (value >= 100000000) {
    return `${formatNumber(value / 100000000, 2)}亿`;
  }
  if (value >= 10000) {
    return `${formatNumber(value / 10000, 2)}万`;
  }
  return formatNumber(value, 0);
}

/**
 * 添加涨跌颜色类名
 * @param value 涨跌幅值
 * @returns CSS类名
 */
export function getChangeClass(value: number | undefined | null): string {
  if (value === undefined || value === null) return '';
  return value >= 0 ? 'up-text' : 'down-text';
}