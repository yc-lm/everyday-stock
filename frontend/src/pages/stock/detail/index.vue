<template>
  <div v-loading="loading">
    <!-- Basic info card -->
    <t-card title="基本信息" :bordered="false" class="info-card">
      <t-descriptions :column="4">
        <t-descriptions-item label="股票代码">{{ stockDetail?.basic?.code || '-' }}</t-descriptions-item>
        <t-descriptions-item label="股票名称">{{ stockDetail?.basic?.name || '-' }}</t-descriptions-item>
        <t-descriptions-item label="所属行业">{{ stockDetail?.basic?.industry || '-' }}</t-descriptions-item>
        <t-descriptions-item label="所属市场">{{ stockDetail?.basic?.market || '-' }}</t-descriptions-item>
      </t-descriptions>
    </t-card>

    <!-- Today quote card -->
    <t-card title="今日行情" :bordered="false" class="quote-card">
      <t-row :gutter="16">
        <t-col :span="3">
          <t-statistic title="收盘价" :value="todayQuote?.close || 0" unit="元" />
        </t-col>
        <t-col :span="3">
          <t-statistic
            title="涨跌幅"
            :value="todayQuote?.change_rate || 0"
            unit="%"
            :trend="todayQuote?.change_rate >= 0 ? 'increase' : 'decrease'"
          />
        </t-col>
        <t-col :span="3">
          <t-statistic title="涨跌额" :value="todayQuote?.change_amount || 0" unit="元" />
        </t-col>
        <t-col :span="3">
          <div class="custom-statistic">
            <div class="title">成交量</div>
            <div class="value">{{ formatBigNumber(todayQuote?.volume) }}</div>
          </div>
        </t-col>
      </t-row>
      <t-descriptions :column="4" class="quote-details">
        <t-descriptions-item label="开盘价">{{ todayQuote?.open || '-' }}</t-descriptions-item>
        <t-descriptions-item label="最高价">{{ todayQuote?.high || '-' }}</t-descriptions-item>
        <t-descriptions-item label="最低价">{{ todayQuote?.low || '-' }}</t-descriptions-item>
        <t-descriptions-item label="振幅">{{ formatPercent(todayQuote?.amplitude) }}</t-descriptions-item>
        <t-descriptions-item label="换手率">{{ formatPercent(todayQuote?.turnoverrate) }}</t-descriptions-item>
        <t-descriptions-item label="成交额">{{ formatBigNumber(todayQuote?.turnover) }}</t-descriptions-item>
      </t-descriptions>
    </t-card>

    <!-- Days selector -->
    <t-card :bordered="false" class="chart-card">
      <t-row justify="space-between" align="middle" class="chart-header">
        <t-radio-group v-model="days" @change="handleDaysChange">
          <t-radio-button value="30">30天</t-radio-button>
          <t-radio-button value="60">60天</t-radio-button>
          <t-radio-button value="90">90天</t-radio-button>
        </t-radio-group>
      </t-row>

      <!-- K-line chart -->
      <stock-chart 
        :data="stockDetail?.kline || []" 
        :ma5="stockDetail?.ma5" 
        :ma10="stockDetail?.ma10" 
        :ma20="stockDetail?.ma20"
        height="500px"
      />
    </t-card>

    <!-- Stats card -->
    <t-card title="统计指标" :bordered="false" class="stats-card">
      <t-row :gutter="16">
        <t-col :span="3">
          <t-statistic title="累计涨跌幅" :value="stats?.totalChangeRate || 0" unit="%" />
        </t-col>
        <t-col :span="3">
          <t-statistic title="最大涨幅" :value="stats?.maxGain || 0" unit="%" trend="increase" />
        </t-col>
        <t-col :span="3">
          <t-statistic title="最大跌幅" :value="stats?.maxLoss || 0" unit="%" trend="decrease" />
        </t-col>
        <t-col :span="3">
          <div class="custom-statistic">
            <div class="title">平均成交量</div>
            <div class="value">{{ formatBigNumber(stats?.avgVolume) }}</div>
          </div>
        </t-col>
      </t-row>
    </t-card>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { useRoute } from 'vue-router';

import StockChart from '@/components/StockChart.vue';
import { getStockDetail, type StockDetail } from '@/api/stock';
import { formatPercent, formatBigNumber } from '@/utils/format';

defineOptions({
  name: 'StockDetail',
});

const route = useRoute();
const loading = ref(false);
const stockDetail = ref<StockDetail | null>(null);
const days = ref(30);

const todayQuote = computed(() => {
  if (!stockDetail.value?.kline || stockDetail.value.kline.length === 0) return null;
  return stockDetail.value.kline[stockDetail.value.kline.length - 1];
});

const stats = computed(() => {
  if (!stockDetail.value?.kline || stockDetail.value.kline.length === 0) return null;
  
  const kline = stockDetail.value.kline;
  const first = kline[0];
  const last = kline[kline.length - 1];
  
  const totalChangeRate = ((last.close - first.close) / first.close) * 100;
  const maxGain = Math.max(...kline.map((item) => item.change_rate));
  const maxLoss = Math.min(...kline.map((item) => item.change_rate));
  const avgVolume = kline.reduce((sum, item) => sum + item.volume, 0) / kline.length;
  
  return {
    totalChangeRate,
    maxGain,
    maxLoss,
    avgVolume,
  };
});

const fetchStockDetail = async () => {
  const code = route.params.code as string;
  if (!code) return;

  loading.value = true;
  try {
    stockDetail.value = await getStockDetail(code, days.value);
  } catch (error) {
    console.error('Failed to fetch stock detail:', error);
  } finally {
    loading.value = false;
  }
};

const handleDaysChange = () => {
  fetchStockDetail();
};

watch(
  () => route.params.code,
  () => {
    fetchStockDetail();
  }
);

onMounted(() => {
  fetchStockDetail();
});
</script>

<style lang="less" scoped>
.info-card,
.quote-card,
.chart-card,
.stats-card {
  margin-bottom: var(--td-comp-margin-xxl);
}

.quote-details {
  margin-top: var(--td-comp-margin-xl);
}

.chart-header {
  margin-bottom: var(--td-comp-margin-xl);
}

.chart-card {
  :deep(.t-card__body) {
    padding: var(--td-comp-paddingTB-xl) var(--td-comp-paddingLR-xxl);
  }
}

.custom-statistic {
  .title {
    font: var(--td-font-body-medium);
    color: var(--td-text-color-secondary);
    margin-bottom: var(--td-comp-margin-s);
  }
  .value {
    font-size: var(--td-font-size-headline-medium);
    line-height: var(--td-line-height-headline-medium);
    color: var(--td-text-color-primary);
    font-weight: 600;
  }
}
</style>