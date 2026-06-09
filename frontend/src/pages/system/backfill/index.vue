<template>
  <div class="backfill-container">
    <!-- 创建任务 -->
    <t-card title="创建回补任务" :bordered="false" class="create-card">
      <t-form :data="formData" @submit="handleCreateTask">
        <t-form-item label="开始日期" name="start_date">
          <t-date-picker
            v-model="formData.start_date"
            :disable-date="{ before: '2020-01-01', after: today }"
            clearable
            placeholder="选择开始日期"
          />
        </t-form-item>
        <t-form-item label="结束日期" name="end_date">
          <t-date-picker
            v-model="formData.end_date"
            :disable-date="{ before: formData.start_date, after: today }"
            clearable
            placeholder="选择结束日期"
          />
        </t-form-item>
        <t-form-item>
          <t-space>
            <t-button theme="primary" type="submit" :loading="creating">
              开始回补
            </t-button>
            <t-button theme="default" @click="handleReset">
              重置
            </t-button>
          </t-space>
        </t-form-item>
      </t-form>

      <t-alert v-if="createError" theme="error" :message="createError" />
      <t-alert v-if="createSuccess" theme="success" :message="createSuccess" />
    </t-card>

    <!-- 任务列表 -->
    <t-card title="任务列表" :bordered="false" class="task-list-card">
      <template #actions>
        <t-space>
          <t-button theme="danger" @click="handleDeleteAll" :loading="deletingAll">
            清空所有
          </t-button>
          <t-button theme="default" @click="refreshTasks">
            <template #icon><refresh-icon /></template>
            刷新
          </t-button>
        </t-space>
      </template>

      <t-table
        :data="taskList"
        :columns="columns"
        row-key="task_id"
        :loading="loading"
        size="medium"
      >
        <template #progress="{ row }">
          <t-progress
            :percentage="row.progress"
            :theme="getProgressTheme(row.status)"
            :label="`${row.completed_days}/${row.total_days || '-'}`"
          />
        </template>
        <template #status="{ row }">
          <div>
            <t-tag :theme="getStatusTheme(row.status)">
              {{ getStatusText(row.status) }}
            </t-tag>
            <div
              v-if="row.status === 'failed' && row.error_message"
              class="error-hint"
            >
              {{ row.error_message.length > 50 ? row.error_message.substring(0, 50) + '...' : row.error_message }}
            </div>
          </div>
        </template>
        <template #records="{ row }">
          <span>{{ row.total_records }} 条</span>
        </template>
        <template #operation="{ row }">
          <t-space>
            <t-button
              v-if="row.status === 'running'"
              size="small"
              theme="warning"
              @click="handleCancelTask(row.task_id)"
            >
              取消
            </t-button>
            <t-button
              v-if="row.status === 'failed'"
              size="small"
              theme="primary"
              @click="handleRetryTask(row.task_id)"
            >
              重试
            </t-button>
            <t-button
              v-if="['completed', 'failed'].includes(row.status)"
              size="small"
              theme="default"
              @click="handleValidateTask(row.task_id)"
              :loading="validating && currentValidateTask === row.task_id"
            >
              验证
            </t-button>
            <t-button
              v-if="row.status === 'completed'"
              size="small"
              theme="default"
              @click="handleViewDetail(row)"
            >
              查看
            </t-button>
            <t-button
              v-if="['completed', 'failed', 'cancelled'].includes(row.status)"
              size="small"
              theme="danger"
              @click="handleDeleteTask(row.task_id)"
            >
              删除
            </t-button>
          </t-space>
        </template>
      </t-table>
    </t-card>

    <!-- 任务详情对话框 -->
    <t-dialog
      v-model:visible="detailDialogVisible"
      header="任务详情"
      width="600px"
    >
      <t-descriptions v-if="currentTask" :column="2">
        <t-descriptions-item label="任务ID">{{ currentTask.task_id }}</t-descriptions-item>
        <t-descriptions-item label="状态">
          <t-tag :theme="getStatusTheme(currentTask.status)">
            {{ getStatusText(currentTask.status) }}
          </t-tag>
        </t-descriptions-item>
        <t-descriptions-item label="开始日期">{{ currentTask.start_date }}</t-descriptions-item>
        <t-descriptions-item label="结束日期">{{ currentTask.end_date }}</t-descriptions-item>
        <t-descriptions-item label="总交易日">{{ currentTask.total_days || '-' }}</t-descriptions-item>
        <t-descriptions-item label="已完成">{{ currentTask.completed_days }}</t-descriptions-item>
        <t-descriptions-item label="总记录数">{{ currentTask.total_records }}</t-descriptions-item>
        <t-descriptions-item label="进度">
          <t-progress :percentage="currentTask.progress" />
        </t-descriptions-item>
        <t-descriptions-item label="创建时间">{{ formatTime(currentTask.created_at) }}</t-descriptions-item>
        <t-descriptions-item label="开始时间">{{ formatTime(currentTask.started_at) }}</t-descriptions-item>
        <t-descriptions-item label="完成时间">{{ formatTime(currentTask.completed_at) }}</t-descriptions-item>
        <t-descriptions-item v-if="currentTask.error_message" label="错误信息" :span="2">
          <t-alert theme="error" :message="currentTask.error_message" />
        </t-descriptions-item>
      </t-descriptions>
    </t-dialog>

    <!-- 数据验证对话框 -->
    <t-dialog
      v-model:visible="validateDialogVisible"
      header="数据验证结果"
      width="800px"
    >
      <div v-if="validating" class="loading-container">
        <t-loading text="正在验证数据..." />
      </div>

      <div v-if="validateError && !validating">
        <t-alert theme="error" :message="validateError" />
      </div>

      <div v-if="validateResult && !validating">
        <t-card title="验证摘要" :bordered="false">
          <t-row :gutter="16">
            <t-col :span="3">
              <t-statistic title="总交易日" :value="validateResult.summary.total_dates" />
            </t-col>
            <t-col :span="3">
              <t-statistic title="完整数据" :value="validateResult.summary.complete_dates" theme="success" />
            </t-col>
            <t-col :span="3">
              <t-statistic title="不完整" :value="validateResult.summary.incomplete_dates" theme="warning" />
            </t-col>
            <t-col :span="3">
              <t-statistic title="缺失数据" :value="validateResult.summary.missing_dates" theme="error" />
            </t-col>
          </t-row>
          <t-divider />
          <t-row>
            <t-col :span="12">
              <t-statistic
                title="完整率"
                :value="validateResult.summary.completeness_rate"
                unit="%"
                :theme="validateResult.summary.completeness_rate >= 95 ? 'success' : 'warning'"
              />
            </t-col>
          </t-row>
        </t-card>

        <t-card title="每日数据统计" :bordered="false" style="margin-top: 16px">
          <t-table
            :data="validateResult.details"
            :columns="[
              { colKey: 'date', title: '日期', width: 120 },
              { colKey: 'count', title: '数据量', width: 100, align: 'right' },
              { colKey: 'status', title: '状态', width: 100 }
            ]"
            row-key="date"
            size="small"
            max-height="400px"
          >
            <template #status="{ row }">
              <t-tag :theme="row.status === 'complete' ? 'success' : row.status === 'incomplete' ? 'warning' : 'error'">
                {{ row.status === 'complete' ? '完整' : row.status === 'incomplete' ? '不完整' : '缺失' }}
              </t-tag>
            </template>
          </t-table>
        </t-card>
      </div>
    </t-dialog>
  </div>
</template>

<script setup lang="ts">
import { RefreshIcon } from 'tdesign-icons-vue-next';
import { DialogPlugin } from 'tdesign-vue-next';
import type { PrimaryTableCol } from 'tdesign-vue-next';
import { onMounted, onUnmounted, ref } from 'vue';

import {
  createBackfillTask,
  getBackfillTasks,
  getBackfillTask,
  cancelBackfillTask,
  retryBackfillTask,
  validateBackfillData,
  deleteBackfillTask,
  deleteAllBackfillTasks,
  type BackfillTask,
  type BackfillTaskCreate,
} from '@/api/system';

defineOptions({
  name: 'SystemBackfill',
});

const today = new Date().toISOString().split('T')[0];

const formData = ref<BackfillTaskCreate>({
  start_date: '2024-01-01',
  end_date: today,
});

const loading = ref(false);
const creating = ref(false);
const deletingAll = ref(false);
const validating = ref(false);
const currentValidateTask = ref('');
const taskList = ref<BackfillTask[]>([]);
const createError = ref('');
const createSuccess = ref('');
const detailDialogVisible = ref(false);
const currentTask = ref<BackfillTask | null>(null);
const validateDialogVisible = ref(false);
const validateResult = ref<any>(null);
const validateError = ref('');

const columns: PrimaryTableCol[] = [
  { colKey: 'task_id', title: '任务ID', width: 280, ellipsis: true },
  { colKey: 'start_date', title: '开始日期', width: 120 },
  { colKey: 'end_date', title: '结束日期', width: 120 },
  { colKey: 'status', title: '状态', width: 160 },
  { colKey: 'progress', title: '进度', width: 200 },
  { colKey: 'records', title: '记录数', width: 120 },
  { colKey: 'created_at', title: '创建时间', width: 160 },
  { colKey: 'operation', title: '操作', width: 120, fixed: 'right' },
];

// 定时轮询任务进度
let pollingTimer: number | null = null;
let pollingErrorCount = 0;
const MAX_POLLING_ERRORS = 3;

const startPolling = () => {
  pollingTimer = window.setInterval(async () => {
    // 只轮询运行中的任务
    const runningTasks = taskList.value.filter(t => t.status === 'running');

    if (runningTasks.length > 0) {
      for (const task of runningTasks) {
        try {
          const updated = await getBackfillTask(task.task_id);

          const index = taskList.value.findIndex(t => t.task_id === task.task_id);
          if (index !== -1) {
            // 使用 splice 确保 Vue 响应式更新
            taskList.value.splice(index, 1, updated);
          }
          // 成功后重置错误计数
          pollingErrorCount = 0;
        } catch (error) {
          pollingErrorCount++;
          console.error('轮询任务进度失败:', error);

          // 连续失败超过阈值，停止轮询并提示
          if (pollingErrorCount >= MAX_POLLING_ERRORS) {
            stopPolling();
            createError.value = `任务状态轮询连续失败 ${MAX_POLLING_ERRORS} 次，已停止轮询。请手动刷新。`;
            break;
          }
        }
      }
    }
  }, 1000);
};

const stopPolling = () => {
  if (pollingTimer) {
    clearInterval(pollingTimer);
    pollingTimer = null;
  }
};

const refreshTasks = async () => {
  loading.value = true;
  try {
    const response = await getBackfillTasks();
    taskList.value = response.list || [];
  } catch (error: any) {
    console.error('获取任务列表失败:', error);
  } finally {
    loading.value = false;
  }
};

const handleCreateTask = async () => {
  createError.value = '';
  createSuccess.value = '';

  if (!formData.value.start_date || !formData.value.end_date) {
    createError.value = '请选择日期范围';
    return;
  }

  creating.value = true;
  try {
    const response = await createBackfillTask(formData.value);
    createSuccess.value = `任务创建成功！任务ID: ${response.task_id}`;

    // 刷新任务列表
    await refreshTasks();
  } catch (error: any) {
    createError.value = error.message || '创建任务失败';
  } finally {
    creating.value = false;
  }
};

const handleReset = () => {
  formData.value = {
    start_date: '2024-01-01',
    end_date: today,
  };
  createError.value = '';
  createSuccess.value = '';
};

const handleCancelTask = async (taskId: string) => {
  try {
    await cancelBackfillTask(taskId);
    await refreshTasks();
  } catch (error: any) {
    createError.value = error.message || '取消任务失败';
  }
};

const handleRetryTask = async (taskId: string) => {
  try {
    const response = await retryBackfillTask(taskId);
    createSuccess.value = `重试任务创建成功！新任务ID: ${response.task_id}`;
    await refreshTasks();
  } catch (error: any) {
    createError.value = error.message || '重试任务失败';
  }
};

const handleDeleteTask = async (taskId: string) => {
  const confirmDialog = DialogPlugin.confirm({
    header: '确认删除',
    body: '确定要删除该回补任务记录吗？此操作不可恢复。',
    confirmBtn: { content: '确认删除', theme: 'danger' },
    onConfirm: async () => {
      confirmDialog.hide();
      try {
        await deleteBackfillTask(taskId);
        await refreshTasks();
      } catch (error: any) {
        createError.value = error.message || '删除任务失败';
      }
    },
  });
};

const handleDeleteAll = async () => {
  const confirmDialog = DialogPlugin.confirm({
    header: '确认清空',
    body: '确定要删除所有回补任务记录吗？此操作不可恢复。',
    confirmBtn: { content: '确认清空', theme: 'danger' },
    onConfirm: async () => {
      confirmDialog.hide();
      deletingAll.value = true;
      try {
        const response = await deleteAllBackfillTasks();
        await refreshTasks();
        createSuccess.value = `已删除 ${response.deleted_count} 条任务记录`;
      } catch (error: any) {
        createError.value = error.message || '清空任务失败';
      } finally {
        deletingAll.value = false;
      }
    },
  });
};

const handleValidateTask = async (taskId: string) => {
  currentValidateTask.value = taskId;
  validating.value = true;
  validateDialogVisible.value = true;
  validateResult.value = null;
  validateError.value = '';

  try {
    const response = await validateBackfillData(taskId);
    validateResult.value = response;
  } catch (error: any) {
    console.error('验证数据失败:', error);
    validateError.value = error.message || '验证数据失败，请查看后端日志';
    // 保持对话框打开，显示错误信息
  } finally {
    validating.value = false;
    currentValidateTask.value = '';
  }
};

const handleViewDetail = (task: BackfillTask) => {
  currentTask.value = task;
  detailDialogVisible.value = true;
};

const getStatusText = (status: string): string => {
  const statusMap = {
    pending: '待执行',
    running: '执行中',
    paused: '已暂停',
    completed: '已完成',
    failed: '失败',
    cancelled: '已取消',
  };
  return statusMap[status] || status;
};

const getStatusTheme = (status: string): string => {
  const themeMap = {
    pending: 'default',
    running: 'primary',
    paused: 'warning',
    completed: 'success',
    failed: 'danger',
    cancelled: 'default',
  };
  return themeMap[status] || 'default';
};

const getProgressTheme = (status: string): string => {
  if (status === 'completed') return 'success';
  if (status === 'failed') return 'error';
  if (status === 'cancelled') return 'warning';
  return 'primary';
};

const formatTime = (time?: string): string => {
  if (!time) return '-';
  return time.replace('T', ' ').split('.')[0];
};

onMounted(async () => {
  await refreshTasks();
  startPolling();
});

onUnmounted(() => {
  stopPolling();
});
</script>

<style lang="less" scoped>
.backfill-container {
  .create-card,
  .task-list-card {
    margin-bottom: var(--td-comp-margin-xl);
  }

  .error-hint {
    color: var(--td-error-color);
    font-size: 12px;
    margin-top: 2px;
    line-height: 1.4;
    word-break: break-all;
  }
}
</style>
