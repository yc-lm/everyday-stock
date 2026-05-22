<template>
  <div>
    <!-- Filter component -->
    <stock-filter 
      @search="handleSearch" 
      @reset="handleReset"
      @filter-change="handleFilterChange"
    />

    <!-- Column config button -->
    <t-card :bordered="false" class="list-card-container">
      <t-row justify="space-between" class="toolbar">
        <div class="left-operation">
          <t-button theme="primary" @click="openColumnDialog">
            <template #icon><SettingIcon /></template>
            列配置
          </t-button>
        </div>
        <div class="right-info">
          <span class="total-info">共 {{ total }} 条数据</span>
        </div>
      </t-row>

      <!-- Stock table -->
      <t-table
        :data="stockList"
        :columns="visibleColumns"
        row-key="code"
        :loading="loading"
        :pagination="pagination"
        :header-affixed-top="headerAffixedTop"
        @page-change="handlePageChange"
      >
        <template #changeRate="{ row }">
          <span :class="getChangeClass(row.changeRate)">{{ formatPercent(row.changeRate) }}</span>
        </template>
        <template #name="{ row }">
          <t-link theme="primary" @click="goToDetail(row.code)">{{ row.name }}</t-link>
        </template>
        <template #volume="{ row }">
          {{ formatBigNumber(row.volume) }}
        </template>
        <template #turnover="{ row }">
          {{ formatBigNumber(row.turnover) }}
        </template>
        <template #operation="{ row }">
          <t-link theme="primary" hover="color" @click="goToDetail(row.code)">详情</t-link>
        </template>
      </t-table>
    </t-card>

    <!-- Column config dialog -->
    <t-dialog
      v-model:visible="columnDialogVisible"
      header="列配置"
      width="500px"
      @confirm="saveColumnConfig"
    >
      <t-checkbox-group v-model="selectedColumns">
        <t-checkbox v-for="col in allColumns" :key="col.colKey" :value="col.colKey">
          {{ col.title }}
        </t-checkbox>
      </t-checkbox-group>
    </t-dialog>
  </div>
</template>

<script setup lang="ts">
import { SettingIcon } from 'tdesign-icons-vue-next';
import type { PrimaryTableCol } from 'tdesign-vue-next';
import { computed, onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';

import StockFilter from '@/components/StockFilter.vue';
import { prefix } from '@/config/global';
import { useSettingStore } from '@/store';
import { getStockList, type StockListParams, type StockItem, type StockListResponse } from '@/api/stock';
import { formatPercent, formatBigNumber, getChangeClass } from '@/utils/format';

defineOptions({
  name: 'StockList',
});

interface StockFilters {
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

const store = useSettingStore();
const router = useRouter();
const loading = ref(false);
const stockList = ref<StockItem[]>([]);
const total = ref(0);
const page = ref(1);
const pageSize = ref(20);

const filters = ref<StockFilters>({
  date: new Date().toISOString().split('T')[0],
});

const columnDialogVisible = ref(false);
const selectedColumns = ref<string[]>(['code', 'name', 'date', 'close', 'changeRate', 'volume', 'turnover', 'operation']);

const allColumns: PrimaryTableCol[] = [
  { colKey: 'code', title: '代码', width: 100, fixed: 'left' },
  { colKey: 'name', title: '名称', width: 120 },
  { colKey: 'date', title: '日期', width: 100 },
  { colKey: 'close', title: '收盘价', width: 100, align: 'right' },
  { colKey: 'changeRate', title: '涨跌幅', width: 100, align: 'right' },
  { colKey: 'changeAmount', title: '涨跌额', width: 100, align: 'right' },
  { colKey: 'volume', title: '成交量', width: 120, align: 'right', ellipsis: true },
  { colKey: 'turnover', title: '成交额', width: 120, align: 'right', ellipsis: true },
  { colKey: 'amplitude', title: '振幅', width: 80, align: 'right' },
  { colKey: 'turnoverrate', title: '换手率', width: 80, align: 'right' },
  { colKey: 'peRatio', title: 'PE', width: 80, align: 'right' },
  { colKey: 'industry', title: '行业', width: 100 },
  { colKey: 'market', title: '市场', width: 80 },
  { colKey: 'operation', title: '操作', width: 100, fixed: 'right', align: 'right' },
];

const visibleColumns = computed(() => {
  return allColumns.filter((col) => selectedColumns.value.includes(col.colKey as string));
});

const pagination = computed(() => ({
  defaultPageSize: pageSize.value,
  total: total.value,
  defaultCurrent: page.value,
}));

const headerAffixedTop = computed(
  () =>
    ({
      offsetTop: store.isUseTabsRouter ? 48 : 0,
      container: `.${prefix}-layout`,
    }) as any
);

const fetchStockList = async () => {
  loading.value = true;
  try {
    const params: StockListParams = {
      ...filters.value,
      page: page.value,
      page_size: pageSize.value,
    };
    const response = await getStockList(params);
    stockList.value = response.list || [];
    total.value = response.total || 0;
  } catch (error) {
    console.error('Failed to fetch stock list:', error);
  } finally {
    loading.value = false;
  }
};

const handleSearch = (newFilters: StockFilters) => {
  filters.value = newFilters;
  page.value = 1;
  fetchStockList();
};

const handleReset = () => {
  filters.value = {
    date: new Date().toISOString().split('T')[0],
  };
  page.value = 1;
  fetchStockList();
};

const handleFilterChange = (newFilters: StockFilters) => {
  filters.value = newFilters;
};

const handlePageChange = (curr: { current: number; pageSize: number }) => {
  page.value = curr.current;
  pageSize.value = curr.pageSize;
  fetchStockList();
};

const openColumnDialog = () => {
  columnDialogVisible.value = true;
};

const saveColumnConfig = () => {
  columnDialogVisible.value = false;
};

const goToDetail = (code: string) => {
  router.push(`/stock/detail/${code}`);
};

onMounted(() => {
  fetchStockList();
});
</script>

<style lang="less" scoped>
.list-card-container {
  padding: var(--td-comp-paddingTB-xxl) var(--td-comp-paddingLR-xxl);

  :deep(.t-card__body) {
    padding: 0;
  }
}

.toolbar {
  margin-bottom: var(--td-comp-margin-xl);
}

.left-operation {
  display: flex;
  align-items: center;
}

.right-info {
  display: flex;
  align-items: center;
  color: var(--td-text-color-secondary);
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