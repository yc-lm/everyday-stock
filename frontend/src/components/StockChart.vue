<template>
  <div class="stock-chart-container">
    <!-- Overlay toggle buttons -->
    <div class="chart-toolbar">
      <div class="overlay-buttons">
        <t-button
          v-for="overlay in overlayOptions"
          :key="overlay.key"
          :variant="activeOverlays.includes(overlay.key) ? 'base' : 'outline'"
          size="small"
          @click="toggleOverlay(overlay.key)"
        >
          {{ overlay.name }}
        </t-button>
      </div>
    </div>

    <!-- Chart area -->
    <div ref="chartRef" class="chart-area" :style="{ height: height }"></div>

    <!-- Indicator Tab bar -->
    <div class="indicator-tabs">
      <div class="tabs-scroll">
        <button
          v-for="ind in subchartIndicators"
          :key="ind.key"
          :class="['tab-btn', { active: activeTab === ind.key }]"
          @click="activeTab = ind.key"
        >
          {{ ind.name }}
        </button>
      </div>
      <div v-if="activeConfig" class="indicator-desc">
        {{ activeConfig.description }}
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { BarChart, CandlestickChart, LineChart, ScatterChart } from 'echarts/charts';
import * as echarts from 'echarts/core';
import {
  GridComponent,
  TooltipComponent,
  DataZoomComponent,
} from 'echarts/components';
import { CanvasRenderer } from 'echarts/renderers';
import { onMounted, onUnmounted, ref, computed, watch } from 'vue';

import type { KlineItem, IndicatorItem } from '@/api/stock';
import { SUBCHART_INDICATORS, OVERLAY_INDICATORS } from '@/config/indicators';

echarts.use([
  CandlestickChart, BarChart, LineChart, ScatterChart,
  GridComponent, TooltipComponent, DataZoomComponent,
  CanvasRenderer,
]);

interface Props {
  klineData: KlineItem[];
  indicatorData: IndicatorItem[];
  width?: string;
  height?: string;
}

const props = withDefaults(defineProps<Props>(), {
  width: '100%',
  height: '600px',
});

const chartRef = ref<HTMLElement>();
let chart: echarts.ECharts | null = null;

const overlayOptions = [
  { key: 'ma50', name: 'MA50' },
  { key: 'ma200', name: 'MA200' },
  ...OVERLAY_INDICATORS,
];

const subchartIndicators = SUBCHART_INDICATORS;
const activeTab = ref('macd');
const activeOverlays = ref<string[]>([]);

const activeConfig = computed(() =>
  subchartIndicators.find((ind) => ind.key === activeTab.value)
);

function toggleOverlay(key: string) {
  const idx = activeOverlays.value.indexOf(key);
  if (idx >= 0) {
    activeOverlays.value.splice(idx, 1);
  } else {
    activeOverlays.value.push(key);
  }
}

function buildOption() {
  if (!props.klineData || props.klineData.length === 0) return null;

  const dates = props.klineData.map((item) => item.date);
  const ohlc = props.klineData.map((item) => [item.open, item.close, item.low, item.high]);
  const volumes = props.klineData.map((item) => item.volume);
  const changes = props.klineData.map((item) => item.change_rate ?? 0);

  // --- Grid layout: K-line 55%, Volume 13%, Sub-chart 13% ---
  const grids = [
    { left: '8%', right: '4%', top: '3%', height: '55%' },
    { left: '8%', right: '4%', top: '62%', height: '13%' },
    { left: '8%', right: '4%', top: '78%', height: '13%' },
  ];

  // --- XAxes (one per grid) ---
  const xAxes = grids.map((g, i) => ({
    type: 'category' as const,
    data: dates,
    gridIndex: i,
    boundaryGap: false,
    axisLine: { onZero: false },
    axisTick: { show: i === 0 },
    splitLine: { show: false },
    axisLabel: { show: i === 0 || i === 2, fontSize: 10 },
    min: 'dataMin',
    max: 'dataMax',
  }));

  // --- YAxes (one per grid) ---
  const yAxes = [
    { scale: true, gridIndex: 0, splitArea: { show: true } },
    { scale: true, gridIndex: 1, splitNumber: 2, axisLabel: { show: false }, axisLine: { show: false }, axisTick: { show: false }, splitLine: { show: false } },
    { scale: true, gridIndex: 2, splitNumber: 2 },
  ];

  // --- DataZoom shared across all 3 grids ---
  const dataZooms = [
    { type: 'inside' as const, xAxisIndex: [0, 1, 2], start: 70, end: 100 },
    { show: true, type: 'slider' as const, xAxisIndex: [0, 1, 2], bottom: '1%', height: 16, start: 70, end: 100 },
  ];

  // --- Series ---
  const series: any[] = [];

  // 1) Candlestick on grid 0
  series.push({
    name: 'K线',
    type: 'candlestick',
    xAxisIndex: 0,
    yAxisIndex: 0,
    data: ohlc,
    itemStyle: { color: '#ef5350', color0: '#26a69a', borderColor: '#ef5350', borderColor0: '#26a69a' },
  });

  // 2) MA5 / MA10 / MA20 always shown on grid 0
  const maLines = [
    { key: 'ma5', name: 'MA5', color: '#f5222d' },
    { key: 'ma10', name: 'MA10', color: '#faad14' },
    { key: 'ma20', name: 'MA20', color: '#1890ff' },
  ];
  for (const ma of maLines) {
    series.push({
      name: ma.name,
      type: 'line',
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: props.klineData.map((item) => (item as any)[ma.key] ?? '-'),
      smooth: true,
      lineStyle: { width: 1 },
      symbol: 'none',
      itemStyle: { color: ma.color },
    });
  }

  // 3) Optional overlay: MA50, MA200 (dashed)
  if (activeOverlays.value.includes('ma50')) {
    series.push({
      name: 'MA50', type: 'line', xAxisIndex: 0, yAxisIndex: 0,
      data: props.klineData.map((item) => item.ma50 ?? '-'),
      smooth: true, lineStyle: { width: 1, type: 'dashed' }, symbol: 'none',
      itemStyle: { color: '#722ed1' },
    });
  }
  if (activeOverlays.value.includes('ma200')) {
    series.push({
      name: 'MA200', type: 'line', xAxisIndex: 0, yAxisIndex: 0,
      data: props.klineData.map((item) => item.ma200 ?? '-'),
      smooth: true, lineStyle: { width: 1, type: 'dashed' }, symbol: 'none',
      itemStyle: { color: '#13c2c2' },
    });
  }

  // 4) Optional overlay: BOLL, SAR, ENE on grid 0
  for (const overlay of OVERLAY_INDICATORS) {
    if (!activeOverlays.value.includes(overlay.key)) continue;
    for (const field of overlay.fields) {
      series.push({
        name: field.name,
        type: overlay.key === 'sar' ? 'scatter' : 'line',
        xAxisIndex: 0,
        yAxisIndex: 0,
        data: props.klineData.map((item) => (item as any)[field.key] ?? '-'),
        smooth: true,
        lineStyle: { width: 1 },
        symbol: overlay.key === 'sar' ? 'circle' : 'none',
        symbolSize: overlay.key === 'sar' ? 3 : 4,
        itemStyle: { color: field.color || undefined },
      });
    }
  }

  // 5) Volume bars on grid 1
  series.push({
    name: '成交量',
    type: 'bar',
    xAxisIndex: 1,
    yAxisIndex: 1,
    data: volumes,
    itemStyle: {
      color: (params: any) => (changes[params.dataIndex] >= 0 ? '#ef5350' : '#26a69a'),
    },
  });

  // 6) Sub-chart indicator on grid 2
  const config = activeConfig.value;
  if (config && props.indicatorData.length > 0) {
    for (const field of config.fields) {
      if (field.type === 'bar') {
        series.push({
          name: field.name,
          type: 'bar',
          xAxisIndex: 2,
          yAxisIndex: 2,
          data: props.indicatorData.map((item) => (item as any)[field.key] ?? '-'),
          itemStyle: {
            color: (params: any) => {
              const val = params.value;
              return val >= 0 ? '#ef5350' : '#26a69a';
            },
          },
        });
      } else {
        series.push({
          name: field.name,
          type: 'line',
          xAxisIndex: 2,
          yAxisIndex: 2,
          data: props.indicatorData.map((item) => (item as any)[field.key] ?? '-'),
          smooth: true,
          lineStyle: { width: 1 },
          symbol: 'none',
          itemStyle: { color: field.color || undefined },
        });
      }
    }
  }

  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
    },
    legend: { show: false },
    grid: grids,
    xAxis: xAxes,
    yAxis: yAxes,
    dataZoom: dataZooms,
    series,
  };
}

function updateChart() {
  if (!chart) return;
  const option = buildOption();
  if (option) {
    chart.setOption(option, true);
  }
}

const resizeChart = () => { chart?.resize(); };

watch([() => props.klineData, () => props.indicatorData, activeTab, activeOverlays], () => {
  updateChart();
}, { deep: true });

onMounted(() => {
  if (!chartRef.value) return;
  chart = echarts.init(chartRef.value);
  updateChart();
  window.addEventListener('resize', resizeChart);
});

onUnmounted(() => {
  chart?.dispose();
  window.removeEventListener('resize', resizeChart);
});
</script>

<style lang="less" scoped>
.stock-chart-container {
  width: 100%;
}

.chart-toolbar {
  display: flex;
  justify-content: flex-start;
  margin-bottom: 8px;
}

.overlay-buttons {
  display: flex;
  gap: 4px;
}

.chart-area {
  width: 100%;
  min-height: 400px;
}

.indicator-tabs {
  border-top: 1px solid var(--td-border-level-1-color);
  padding-top: 4px;
  margin-top: 4px;
}

.tabs-scroll {
  display: flex;
  overflow-x: auto;
  gap: 0;
  scrollbar-width: thin;

  &::-webkit-scrollbar {
    height: 3px;
  }
}

.tab-btn {
  flex-shrink: 0;
  padding: 4px 10px;
  border: none;
  background: transparent;
  color: var(--td-text-color-secondary);
  font-size: 12px;
  cursor: pointer;
  border-bottom: 2px solid transparent;
  transition: all 0.2s;

  &:hover {
    color: var(--td-text-color-primary);
  }

  &.active {
    color: var(--td-brand-color);
    border-bottom-color: var(--td-brand-color);
    font-weight: 500;
  }
}

.indicator-desc {
  font-size: 11px;
  color: var(--td-text-color-placeholder);
  margin-top: 4px;
  padding-left: 4px;
}
</style>
