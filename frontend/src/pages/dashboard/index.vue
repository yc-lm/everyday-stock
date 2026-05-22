<template>
  <div>
    <!-- Top stat cards -->
    <t-row :gutter="16" class="row-container">
      <t-col :span="3">
        <stat-card title="上涨数" :value="dashboard?.up_count || 0" suffix="只" />
      </t-col>
      <t-col :span="3">
        <stat-card title="下跌数" :value="dashboard?.down_count || 0" suffix="只" />
      </t-col>
      <t-col :span="3">
        <stat-card 
          title="平盘数" 
          :value="(dashboard?.total_stocks || 0) - (dashboard?.up_count || 0) - (dashboard?.down_count || 0)" 
          suffix="只" 
        />
      </t-col>
      <t-col :span="3">
        <stat-card title="平均涨跌幅" :value="formatPercent(dashboard?.avg_change_rate)" suffix="" />
      </t-col>
    </t-row>

    <!-- Top gainers and losers tables -->
    <t-row :gutter="16" class="row-container">
      <t-col :span="6">
        <t-card title="涨幅榜 TOP10" :bordered="false">
          <t-table
            :data="dashboard?.top_gainers || []"
            :columns="gainerColumns"
            row-key="code"
            :loading="loading"
            size="small"
          >
            <template #changeRate="{ row }">
              <span :class="getChangeClass(row.changeRate)">{{ formatPercent(row.changeRate) }}</span>
            </template>
            <template #name="{ row }">
              <t-link theme="primary" @click="goToDetail(row.code)">{{ row.name }}</t-link>
            </template>
          </t-table>
        </t-card>
      </t-col>
      <t-col :span="6">
        <t-card title="跌幅榜 TOP10" :bordered="false">
          <t-table
            :data="dashboard?.top_losers || []"
            :columns="loserColumns"
            row-key="code"
            :loading="loading"
            size="small"
          >
            <template #changeRate="{ row }">
              <span :class="getChangeClass(row.changeRate)">{{ formatPercent(row.changeRate) }}</span>
            </template>
            <template #name="{ row }">
              <t-link theme="primary" @click="goToDetail(row.code)">{{ row.name }}</t-link>
            </template>
          </t-table>
        </t-card>
      </t-col>
    </t-row>
  </div>
</template>

<script setup lang="ts">
import type { PrimaryTableCol } from 'tdesign-vue-next';
import { onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';

import StatCard from '@/components/StatCard.vue';
import { formatPercent, formatNumber, getChangeClass } from '@/utils/format';

import { getDashboard, type DashboardData } from '@/api/stock';

defineOptions({
  name: 'DashboardIndex',
});

const router = useRouter();
const loading = ref(false);
const dashboard = ref<DashboardData | null>(null);

const gainerColumns: PrimaryTableCol[] = [
  { colKey: 'code', title: '代码', width: 80 },
  { colKey: 'name', title: '名称', width: 100 },
  { colKey: 'changeRate', title: '涨跌幅', width: 80, align: 'right' },
  { colKey: 'close', title: '收盘价', width: 80, align: 'right' },
  { colKey: 'volume', title: '成交量', width: 100, align: 'right', ellipsis: true },
];

const loserColumns: PrimaryTableCol[] = [
  { colKey: 'code', title: '代码', width: 80 },
  { colKey: 'name', title: '名称', width: 100 },
  { colKey: 'changeRate', title: '涨跌幅', width: 80, align: 'right' },
  { colKey: 'close', title: '收盘价', width: 80, align: 'right' },
  { colKey: 'volume', title: '成交量', width: 100, align: 'right', ellipsis: true },
];

const fetchDashboard = async () => {
  loading.value = true;
  try {
    dashboard.value = await getDashboard();
  } catch (error) {
    console.error('Failed to fetch dashboard:', error);
  } finally {
    loading.value = false;
  }
};

const goToDetail = (code: string) => {
  router.push(`/stock/detail/${code}`);
};

onMounted(() => {
  fetchDashboard();
});
</script>

<style lang="less" scoped>
.row-container:not(:last-child) {
  margin-bottom: 16px;
}

.up-text {
  color: var(--td-error-color);
  font-weight: bold;
}

.down-text {
  color: var(--td-success-color);
  font-weight: bold;
}
</style>