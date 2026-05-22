<template>
  <div ref="chartRef" class="stock-chart" :style="{ width: width, height: height }"></div>
</template>

<script setup lang="ts">
import { BarChart, CandlestickChart, LineChart } from 'echarts/charts';
import * as echarts from 'echarts/core';
import { GridComponent, TooltipComponent, LegendComponent, DataZoomComponent } from 'echarts/components';
import { CanvasRenderer } from 'echarts/renderers';
import { onMounted, onUnmounted, ref, watch } from 'vue';

import type { KlineItem } from '@/api/stock';
import { formatNumber } from '@/utils/format';

echarts.use([CandlestickChart, BarChart, LineChart, GridComponent, TooltipComponent, LegendComponent, DataZoomComponent, CanvasRenderer]);

interface Props {
  data: KlineItem[];
  ma5?: number[];
  ma10?: number[];
  ma20?: number[];
  width?: string;
  height?: string;
}

const props = withDefaults(defineProps<Props>(), {
  width: '100%',
  height: '400px',
});

const chartRef = ref<HTMLElement>();
let chart: echarts.ECharts | null = null;

const initChart = () => {
  if (!chartRef.value) return;

  chart = echarts.init(chartRef.value);
  updateChart();
};

const updateChart = () => {
  if (!chart || !props.data || props.data.length === 0) return;

  const dates = props.data.map((item) => item.date);
  const ohlc = props.data.map((item) => [item.open, item.close, item.low, item.high]);
  const volumes = props.data.map((item) => item.volume);

  // Calculate MA values if not provided
  const calculateMA = (dayCount: number) => {
    const result = [];
    for (let i = 0; i < props.data.length; i++) {
      if (i < dayCount) {
        result.push('-');
      } else {
        let sum = 0;
        for (let j = 0; j < dayCount; j++) {
          sum += props.data[i - j].close;
        }
        result.push((sum / dayCount).toFixed(2));
      }
    }
    return result;
  };

  const ma5Data = props.ma5 || calculateMA(5);
  const ma10Data = props.ma10 || calculateMA(10);
  const ma20Data = props.ma20 || calculateMA(20);

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross',
      },
      formatter: (params: any) => {
        const klineParam = params.find((p: any) => p.seriesType === 'candlestick');
        if (!klineParam) return '';
        const dataIndex = klineParam.dataIndex;
        const item = props.data[dataIndex];
        return `
          <div style="padding: 8px;">
            <div style="font-weight: bold;">${item.date}</div>
            <div>开盘: ${item.open}</div>
            <div>收盘: ${item.close}</div>
            <div>最高: ${item.high}</div>
            <div>最低: ${item.low}</div>
            <div>涨跌幅: ${formatNumber(item.change_rate, 2)}%</div>
            <div>成交量: ${item.volume}</div>
          </div>
        `;
      },
    },
    legend: {
      data: ['K线', 'MA5', 'MA10', 'MA20', '成交量'],
      bottom: 0,
    },
    grid: [
      {
        left: '10%',
        right: '10%',
        top: '5%',
        height: '50%',
      },
      {
        left: '10%',
        right: '10%',
        top: '65%',
        height: '20%',
      },
    ],
    xAxis: [
      {
        type: 'category',
        data: dates,
        boundaryGap: false,
        axisLine: { onZero: false },
        splitLine: { show: false },
        min: 'dataMin',
        max: 'dataMax',
      },
      {
        type: 'category',
        gridIndex: 1,
        data: dates,
        boundaryGap: false,
        axisLine: { onZero: false },
        axisTick: { show: false },
        splitLine: { show: false },
        axisLabel: { show: false },
        min: 'dataMin',
        max: 'dataMax',
      },
    ],
    yAxis: [
      {
        scale: true,
        splitArea: {
          show: true,
        },
      },
      {
        scale: true,
        gridIndex: 1,
        splitNumber: 2,
        axisLabel: { show: false },
        axisLine: { show: false },
        axisTick: { show: false },
        splitLine: { show: false },
      },
    ],
    dataZoom: [
      {
        type: 'inside',
        xAxisIndex: [0, 1],
        start: 50,
        end: 100,
      },
      {
        show: true,
        xAxisIndex: [0, 1],
        type: 'slider',
        top: '90%',
        start: 50,
        end: 100,
      },
    ],
    series: [
      {
        name: 'K线',
        type: 'candlestick',
        data: ohlc,
        itemStyle: {
          color: '#ef5350',
          color0: '#26a69a',
          borderColor: '#ef5350',
          borderColor0: '#26a69a',
        },
      },
      {
        name: 'MA5',
        type: 'line',
        data: ma5Data,
        smooth: true,
        lineStyle: {
          width: 1,
        },
        symbol: 'none',
      },
      {
        name: 'MA10',
        type: 'line',
        data: ma10Data,
        smooth: true,
        lineStyle: {
          width: 1,
        },
        symbol: 'none',
      },
      {
        name: 'MA20',
        type: 'line',
        data: ma20Data,
        smooth: true,
        lineStyle: {
          width: 1,
        },
        symbol: 'none',
      },
      {
        name: '成交量',
        type: 'bar',
        xAxisIndex: 1,
        yAxisIndex: 1,
        data: volumes,
        itemStyle: {
          color: (params: any) => {
            const dataIndex = params.dataIndex;
            const item = props.data[dataIndex];
            return item.change_rate >= 0 ? '#ef5350' : '#26a69a';
          },
        },
      },
    ],
  };

  chart.setOption(option);
};

const resizeChart = () => {
  if (chart) {
    chart.resize();
  }
};

watch(
  () => props.data,
  () => {
    updateChart();
  },
  { deep: true }
);

onMounted(() => {
  initChart();
  window.addEventListener('resize', resizeChart);
});

onUnmounted(() => {
  if (chart) {
    chart.dispose();
  }
  window.removeEventListener('resize', resizeChart);
});
</script>

<style lang="less" scoped>
.stock-chart {
  min-height: 400px;
}
</style>