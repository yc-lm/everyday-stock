import { request } from '@/utils/request';

export interface BackfillTaskCreate {
  start_date: string;
  end_date: string;
}

export interface BackfillTask {
  task_id: string;
  start_date: string;
  end_date: string;
  status: string;
  progress: number;
  total_days?: number;
  completed_days: number;
  total_records: number;
  error_message?: string;
  created_at: string;
  started_at?: string;
  completed_at?: string;
}

export interface BackfillTaskList {
  total: number;
  list: BackfillTask[];
}

// 创建回补任务
export function createBackfillTask(data: BackfillTaskCreate) {
  return request.post<{ task_id: string; start_date: string; end_date: string }>({
    url: '/system/backfill/create',
    data,
  });
}

// 获取任务列表
export function getBackfillTasks() {
  return request.get<BackfillTaskList>({
    url: '/system/backfill/list',
  });
}

// 获取任务详情（用于轮询进度）
export function getBackfillTask(taskId: string) {
  return request.get<BackfillTask>({
    url: `/system/backfill/${taskId}`,
  });
}

// 取消任务
export function cancelBackfillTask(taskId: string) {
  return request.post<{ task_id: string; status: string }>({
    url: `/system/backfill/${taskId}/cancel`,
  });
}

// 重试任务
export function retryBackfillTask(taskId: string) {
  return request.post<{ task_id: string; original_task_id: string; status: string }>({
    url: `/system/backfill/${taskId}/retry`,
  });
}

// 验证数据完整性
export function validateBackfillData(taskId: string) {
  return request.get<{
    task_id: string;
    summary: {
      total_dates: number;
      complete_dates: number;
      incomplete_dates: number;
      missing_dates: number;
      completeness_rate: number;
    };
    details: Array<{
      date: string;
      count: number;
      status: string;
    }>;
  }>({
    url: `/system/backfill/${taskId}/validate`,
  });
}

// 删除单个任务
export function deleteBackfillTask(taskId: string) {
  return request.delete<{ task_id: string; deleted: boolean }>({
    url: `/system/backfill/${taskId}`,
  });
}

// 删除所有任务
export function deleteAllBackfillTasks() {
  return request.post<{ deleted_count: number }>({
    url: '/system/backfill/delete-all',
  });
}