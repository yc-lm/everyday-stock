<template>
  <div class="calendar-container">
    <!-- 同步交易日历 -->
    <t-card title="同步交易日历" :bordered="false" class="sync-card">
      <t-form :data="syncForm" @submit="handleSync">
        <t-form-item label="开始年份" name="start_year">
          <t-input-number
            v-model="syncForm.start_year"
            :min="2015"
            :max="2030"
            placeholder="开始年份"
          />
        </t-form-item>
        <t-form-item label="结束年份" name="end_year">
          <t-input-number
            v-model="syncForm.end_year"
            :min="2015"
            :max="2030"
            placeholder="结束年份"
          />
        </t-form-item>
        <t-form-item label="交易所" name="exchange">
          <t-select v-model="syncForm.exchange">
            <t-option value="SSE" label="上交所" />
            <t-option value="SZSE" label="深交所" />
          </t-select>
        </t-form-item>
        <t-form-item>
          <t-space>
            <t-button theme="primary" type="submit" :loading="syncing">
              开始同步
            </t-button>
            <t-button theme="default" @click="handleReset">
              重置
            </t-button>
          </t-space>
        </t-form-item>
      </t-form>

      <t-alert v-if="syncError" theme="error" :message="syncError" />
      <t-alert v-if="syncSuccess" theme="success" :message="syncSuccess" />
    </t-card>

    <!-- 已同步的年份统计 -->
    <t-card title="已同步年份统计" :bordered="false" class="stats-card">
      <template #actions>
        <t-button theme="default" @click="refreshStats">
          <template #icon><refresh-icon /></template>
          刷新
        </t-button>
      </template>

      <t-table
        :data="statsList"
        :columns="statsColumns"
        row-key="year"
        :loading="loading"
        size="medium"
      >
        <template #operation="{ row }">
          <t-button
            size="small"
            theme="default"
            @click="handleViewYear(row.year)"
          >
            查看详情
          </t-button>
        </template>
      </t-table>
    </t-card>

    <!-- 交易日历详情对话框 -->
    <t-dialog
      v-model:visible="detailDialogVisible"
      :header="`交易日历详情 - ${currentYear}年`"
      width="800px"
    >
      <t-table
        :data="calendarList"
        :columns="calendarColumns"
        row-key="date"
        size="small"
        max-height="500px"
      >
        <template #is_open="{ row }">
          <t-tag :theme="row.is_open === 1 ? 'success' : 'default'">
            {{ row.is_open === 1 ? '交易日' : '休市' }}
          </t-tag>
        </template>
      </t-table>
    </t-dialog>
  </div>
</template>

<script setup lang="ts">
import { RefreshIcon } from 'tdesign-icons-vue-next';
import type { PrimaryTableCol } from 'tdesign-vue-next';
import { onMounted, ref } from 'vue';

import {
  syncCalendar,
  getCalendarStats,
  getCalendarList,
  type CalendarStats,
  type TradeCalendarData,
} from '@/api/calendar';

defineOptions({
  name: 'SystemCalendar',
});

const syncForm = ref({
  start_year: 2020,
  end_year: 2030,
  exchange: 'SSE',
});

const syncing = ref(false);
const loading = ref(false);
const syncError = ref('');
const syncSuccess = ref('');
const statsList = ref<CalendarStats[]>([]);
const currentYear = ref(0);
const calendarList = ref<TradeCalendarData[]>([]);
const detailDialogVisible = ref(false);

const statsColumns: PrimaryTableCol[] = [
  { colKey: 'year', title: '年份', width: 100 },
  { colKey: 'exchange', title: '交易所', width: 100 },
  { colKey: 'total_days', title: '总天数', width: 100 },
  { colKey: 'trade_days', title: '交易日数', width: 100 },
  { colKey: 'holiday_days', title: '休市天数', width: 100 },
  { colKey: 'operation', title: '操作', width: 100 },
];

const calendarColumns: PrimaryTableCol[] = [
  { colKey: 'date', title: '日期', width: 120 },
  { colKey: 'exchange', title: '交易所', width: 100 },
  { colKey: 'is_open', title: '状态', width: 100 },
  { colKey: 'pretrade_date', title: '上个交易日', width: 120 },
];

const handleSync = async () => {
  syncError.value = '';
  syncSuccess.value = '';

  syncing.value = true;
  try {
    const response = await syncCalendar(
      {
        start_year: syncForm.value.start_year,
        end_year: syncForm.value.end_year,
      },
      syncForm.value.exchange
    );

    if (response.success) {
      syncSuccess.value = `同步成功！新增 ${response.synced_count} 条数据（总共 ${response.total_count || 0} 条）`;
      await refreshStats();
    } else {
      syncError.value = response.error || '同步失败';
    }
  } catch (error: any) {
    syncError.value = error.message || '同步失败';
  } finally {
    syncing.value = false;
  }
};

const handleReset = () => {
  syncForm.value = {
    start_year: 2020,
    end_year: 2030,
    exchange: 'SSE',
  };
  syncError.value = '';
  syncSuccess.value = '';
};

const refreshStats = async () => {
  loading.value = true;
  try {
    const response = await getCalendarStats();
    statsList.value = response.list || [];
  } catch (error: any) {
    console.error('获取统计失败:', error);
  } finally {
    loading.value = false;
  }
};

const handleViewYear = async (year: number) => {
  currentYear.value = year;
  detailDialogVisible.value = true;

  try {
    const response = await getCalendarList(year);
    calendarList.value = response.list || [];
  } catch (error: any) {
    console.error('获取日历详情失败:', error);
  }
};

onMounted(async () => {
  await refreshStats();
});
</script>

<style lang="less" scoped>
.calendar-container {
  .sync-card,
  .stats-card {
    margin-bottom: var(--td-comp-margin-xl);
  }
}
</style>