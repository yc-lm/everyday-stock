<template>
  <div v-loading="loading" class="similar-kline">
    <!-- 四态：错误 -->
    <t-alert v-if="error" theme="error" :message="error" style="margin-bottom: 12px" />

    <!-- 四态：样本不足提示 -->
    <t-alert
      v-if="!loading && !error && data && data.sample_count > 0 && data.sample_count < 10"
      theme="warning"
      message="样本不足，结论仅供参考"
      style="margin-bottom: 12px"
    />

    <!-- 四态：空 -->
    <t-alert
      v-if="!loading && !error && data && data.sample_count === 0"
      theme="info"
      message="历史数据不足以进行相似分析（需 N+5 个交易日）"
      style="margin-bottom: 12px"
    />

    <template v-if="data && data.sample_count > 0">
      <!-- 聚合卡片 -->
      <t-row :gutter="12" class="stat-row">
        <t-col :span="8">
          <t-card :bordered="false" class="stat-card highlight">
            <div class="stat-title">预测后续5日 平均</div>
            <div class="stat-value" :class="upDownClass(data.forecast.avg_return)">
              {{ formatPercent(data.forecast.avg_return) }}
            </div>
          </t-card>
        </t-col>
        <t-col :span="8">
          <t-card :bordered="false" class="stat-card">
            <div class="stat-title">上涨概率</div>
            <div class="stat-value">{{ (data.forecast.win_rate * 100).toFixed(0) }}%</div>
          </t-card>
        </t-col>
        <t-col :span="8">
          <t-card :bordered="false" class="stat-card">
            <div class="stat-title">样本数</div>
            <div class="stat-value">{{ data.sample_count }}</div>
          </t-card>
        </t-col>
      </t-row>

      <!-- 当前股主视图：真实K线 + 预测后续5日 -->
      <t-card :bordered="false" title="当前股票：最近形态 + 预测后续5日" class="hero-card">
        <div class="hero-meta">
          最新收盘 <b>{{ data.query.latest_close }}</b> · 预测
          <b :class="upDownClass(data.forecast.avg_return)">{{ formatPercent(data.forecast.avg_return) }}</b>
        </div>
        <div ref="heroRef" class="hero-chart"></div>
      </t-card>

      <!-- 相似画廊 -->
      <t-card :bordered="false" title="相似实例（相似度 高→低 · 形态段 | 真实后续5日）" class="gallery-card">
        <div
          v-for="(m, idx) in visibleMatches"
          :key="`${m.code}-${m.end_date}-${idx}`"
          class="match-row"
          :class="{ top: idx < 5 }"
        >
          <div class="match-meta">
            <div class="match-name">{{ m.name }} {{ m.code }}</div>
            <div class="match-date">{{ m.end_date || '-' }}</div>
            <div class="match-sim">相似度 {{ (m.similarity * 100).toFixed(0) }}%</div>
            <div class="match-ret" :class="upDownClass(m.return_5d)">后续5日 {{ formatPercent(m.return_5d) }}</div>
          </div>
          <div :ref="(el) => setSparkRef(el, idx)" class="match-spark"></div>
        </div>

        <div v-if="data.matches.length > 5" class="expand-toggle" @click="expanded = !expanded">
          {{ expanded ? '收起' : `展开更多（还有 ${data.matches.length - 5} 条）` }}
        </div>
      </t-card>
    </template>
  </div>
</template>
<script setup lang="ts">
import { LineChart } from 'echarts/charts';
import { GridComponent, MarkLineComponent, TooltipComponent } from 'echarts/components';
import * as echarts from 'echarts/core';
import { CanvasRenderer } from 'echarts/renderers';
import { nextTick, onMounted, onUnmounted, ref, watch } from 'vue';

import type { SimilarityResult, SimilarMatch } from '@/api/stock';
import { getSimilarKlines } from '@/api/stock';

const props = withDefaults(defineProps<Props>(), {
  window: 20,
  sampleSize: 50,
});

echarts.use([LineChart, GridComponent, TooltipComponent, MarkLineComponent, CanvasRenderer]);

interface Props {
  code: string;
  window?: number;
  sampleSize?: number;
}
const loading = ref(false);
const error = ref('');
const data = ref<SimilarityResult | null>(null);
const expanded = ref(false);

const heroRef = ref<HTMLElement>();
let heroChart: echarts.ECharts | null = null;
const sparkRefs = ref<Array<HTMLElement | undefined>>([]);
const sparkCharts: Array<echarts.ECharts | null> = [];

function setSparkRef(el: Element | undefined, idx: number) {
  sparkRefs.value[idx] = el as HTMLElement | undefined;
}

const visibleMatches = ref<SimilarMatch[]>([]);
watch(
  [data, expanded],
  () => {
    if (!data.value) {
      visibleMatches.value = [];
      return;
    }
    visibleMatches.value = expanded.value ? data.value.matches : data.value.matches.slice(0, 5);
  },
  { immediate: true },
);

function upDownClass(v: number) {
  return v > 0 ? 'up' : v < 0 ? 'down' : '';
}
function formatPercent(v: number) {
  const sign = v > 0 ? '+' : '';
  return `${sign}${v.toFixed(2)}%`;
}

async function fetchData() {
  if (!props.code) return;
  loading.value = true;
  error.value = '';
  try {
    data.value = await getSimilarKlines(props.code, {
      window: props.window,
      top_k: 10,
      sample_size: props.sampleSize,
    });
    await nextTick();
    renderHero();
    renderSparks();
  } catch (e: any) {
    error.value = e?.message || '查询失败';
  } finally {
    loading.value = false;
  }
}

// 主视图：查询段真实收盘(实线) + 预测后续5日(虚线)
function renderHero() {
  if (!heroRef.value || !data.value) return;
  if (!heroChart) heroChart = echarts.init(heroRef.value);

  const w = data.value.query.window;
  const realCloses = data.value.query.kline.map((k) => k.close ?? null);
  const latest = data.value.query.latest_close ?? 0;
  const forecastPath = data.value.forecast_path; // 相对收益 [rel1..rel5]

  // x 轴：形态段用日期(或序号)，预测段接续
  const xData: (string | number)[] = data.value.query.kline.map((k) => k.date ?? '');
  for (let i = 1; i <= forecastPath.length; i++) xData.push(`+${i}`);

  // 真实序列：N 个真实点 + null 占位预测段
  const realSeries = [...realCloses, ...forecastPath.map(() => null)];
  // 预测序列：前 N-1 个 null + 最后真实点作起点 + 5 个预测点
  const forecastPrices: (number | null)[] = Array.from({ length: w - 1 }).fill(null);
  forecastPrices.push(latest);
  for (const rel of forecastPath) forecastPrices.push(latest * (1 + rel));

  heroChart.setOption(
    {
      grid: { left: '6%', right: '4%', top: '8%', bottom: '14%' },
      tooltip: { trigger: 'axis' },
      xAxis: {
        type: 'category',
        data: xData,
        boundaryGap: false,
        axisLabel: { fontSize: 10 },
      },
      yAxis: { scale: true },
      series: [
        {
          name: '真实K线',
          type: 'line',
          data: realSeries,
          smooth: true,
          symbol: 'none',
          lineStyle: { width: 2, color: '#0052d9' },
          markLine: {
            symbol: 'none',
            silent: true,
            data: [
              {
                xAxis: w - 1,
                lineStyle: { color: '#999', type: 'dashed' },
                label: { formatter: '结束日' },
              },
            ],
          },
        },
        {
          name: '预测后续5日',
          type: 'line',
          data: forecastPrices,
          smooth: true,
          symbol: 'none',
          lineStyle: { width: 2, type: 'dashed', color: '#e34d59' },
        },
      ],
    },
    true,
  );
}

// 迷你图：形态段(实线) + 真实后续5日(虚线)
function renderSparks() {
  if (!data.value) return;
  // 先清理多余旧实例
  while (sparkCharts.length > visibleMatches.value.length) {
    const c = sparkCharts.pop();
    c?.dispose();
  }
  visibleMatches.value.forEach((m, idx) => {
    const el = sparkRefs.value[idx];
    if (!el) return;
    if (!sparkCharts[idx]) sparkCharts[idx] = echarts.init(el);
    const chart = sparkCharts[idx]!;

    const windowLen = data.value!.query.window;
    const all = m.kline; // 形态段 N + 后续5
    const formCloses = all.slice(0, windowLen).map((k) => k.close ?? null);
    const followCloses = all.slice(windowLen).map((k) => k.close ?? null);
    const formSeries = [...formCloses, ...followCloses.map(() => null)];
    const followSeries: (number | null)[] = Array.from({ length: windowLen - 1 }).fill(null);
    followSeries.push(formCloses[formCloses.length - 1]);
    followSeries.push(...followCloses);

    const xData = all.map((_, i) => i);
    chart.setOption(
      {
        grid: { left: 4, right: 4, top: 4, bottom: 4 },
        xAxis: { type: 'category', show: false, data: xData, boundaryGap: false },
        yAxis: { scale: true, show: false },
        series: [
          {
            type: 'line',
            data: formSeries,
            smooth: true,
            symbol: 'none',
            lineStyle: { width: 1.5, color: '#888' },
          },
          {
            type: 'line',
            data: followSeries,
            smooth: true,
            symbol: 'none',
            lineStyle: {
              width: 1.5,
              type: 'dashed',
              color: m.return_5d >= 0 ? '#e34d59' : '#26a69a',
            },
          },
        ],
      },
      true,
    );
  });
}

const resizeAll = () => {
  heroChart?.resize();
  sparkCharts.forEach((c) => c?.resize());
};

watch(() => props.code, fetchData);
watch(() => props.window, fetchData);
watch(visibleMatches, () => {
  nextTick(renderSparks);
});

onMounted(() => {
  fetchData();
  window.addEventListener('resize', resizeAll);
});
onUnmounted(() => {
  window.removeEventListener('resize', resizeAll);
  heroChart?.dispose();
  sparkCharts.forEach((c) => c?.dispose());
});
</script>
<style lang="less" scoped>
.similar-kline {
  width: 100%;
}

.stat-row {
  margin-bottom: 12px;
}

.stat-card {
  text-align: center;

  .stat-title {
    font-size: 12px;
    color: var(--td-text-color-secondary);
    margin-bottom: 4px;
  }

  .stat-value {
    font-size: 22px;
    font-weight: 600;
  }

  .stat-value.up {
    color: var(--td-error-color);
  }

  .stat-value.down {
    color: var(--td-success-color);
  }

  &.highlight {
    border: 1px solid var(--td-brand-color);
  }
}

.hero-card,
.gallery-card {
  margin-bottom: 12px;
}

.hero-meta {
  margin-bottom: 8px;
  font-size: 13px;
  color: var(--td-text-color-secondary);
}

b.up {
  color: var(--td-error-color);
}

b.down {
  color: var(--td-success-color);
}

.hero-chart {
  width: 100%;
  height: 260px;
}

.match-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px;
  border: 1px solid var(--td-border-level-1-color);
  border-radius: 6px;
  margin-bottom: 6px;

  &.top {
    background: var(--td-bg-color-container-hover);
  }

  .match-meta {
    flex: 0 0 150px;
    font-size: 12px;

    .match-name {
      font-weight: 600;
      color: var(--td-text-color-primary);
    }

    .match-date {
      color: var(--td-text-color-secondary);
    }

    .match-sim {
      color: var(--td-brand-color);
    }

    .match-ret.up {
      color: var(--td-error-color);
    }

    .match-ret.down {
      color: var(--td-success-color);
    }
  }

  .match-spark {
    flex: 1;
    height: 56px;
  }
}

.expand-toggle {
  text-align: center;
  padding: 8px;
  color: var(--td-brand-color);
  cursor: pointer;
  border: 1px dashed var(--td-border-level-2-color);
  border-radius: 6px;

  &:hover {
    background: var(--td-bg-color-container-hover);
  }
}
</style>
