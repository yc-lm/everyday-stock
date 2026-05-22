# 历史数据回补功能设计方案

## 一、功能概述

在系统设置模块中添加"历史数据回补"功能，支持：
- 可视化选择时间范围
- 提交后台任务执行回补
- 实时查看任务进度和状态
- 支持任务暂停/恢复

---

## 二、架构设计

### 2.1 技术方案

**后端：**
- FastAPI + SQLAlchemy
- 后台任务：Python threading + 任务队列
- 进度保存：JSON文件 + 数据库记录

**前端：**
- Vue 3 + TDesign
- 时间范围选择组件
- 任务列表展示
- 进度实时更新

### 2.2 API设计

```
POST /api/system/backfill/create     创建回补任务
GET  /api/system/backfill/list       获取任务列表
GET  /api/system/backfill/{task_id}  获取任务详情/进度
POST /api/system/backfill/{task_id}/cancel  取消任务
```

### 2.3 任务状态

```python
TASK_STATUS = {
    'pending': '待执行',
    'running': '执行中',
    'paused': '已暂停',
    'completed': '已完成',
    'failed': '失败',
    'cancelled': '已取消'
}
```

---

## 三、数据库设计

### 3.1 任务记录表

```sql
CREATE TABLE system_backfill_task (
    id INT PRIMARY KEY AUTO_INCREMENT,
    task_id VARCHAR(36) UNIQUE NOT NULL,  -- UUID
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL,
    progress INT DEFAULT 0,  -- 进度百分比
    total_days INT,          -- 总交易日数
    completed_days INT DEFAULT 0,
    total_records INT DEFAULT 0,
    error_message TEXT,
    created_at DATETIME NOT NULL,
    started_at DATETIME,
    completed_at DATETIME,
    updated_at DATETIME
);
```

### 3.2 任务日志表（可选）

```sql
CREATE TABLE system_backfill_log (
    id INT PRIMARY KEY AUTO_INCREMENT,
    task_id VARCHAR(36) NOT NULL,
    log_time DATETIME NOT NULL,
    level VARCHAR(10),      -- info/warning/error
    message TEXT
);
```

---

## 四、实现步骤

### Phase 1: 后端实现

1. 创建任务管理模块
   - `backend/app/models/system.py` - 任务模型
   - `backend/app/schemas/system.py` - 任务Schema
   - `backend/app/routers/system.py` - API路由
   - `backend/app/services/backfill.py` - 后台执行服务

2. 核心功能：
   - 任务创建和UUID生成
   - 后台线程执行
   - 进度更新机制
   - 限流控制（0.2秒间隔）
   - 错误重试（3次）
   - 数据验证

### Phase 2: 前端实现

1. 路由配置
   - `frontend/src/router/modules/system.ts`
   - 菜单添加到"系统设置"

2. 页面组件
   - `frontend/src/pages/system/backfill/index.vue`
   - 时间范围选择（日期范围组件）
   - 任务列表表格
   - 进度条显示
   - 操作按钮（创建/取消/刷新）

3. API调用
   - `frontend/src/api/system.ts`

---

## 五、关键代码结构

### 5.1 后端任务执行

```python
# backend/app/services/backfill.py

import threading
import uuid
import time
import json
from datetime import date
from pathlib import Path

class BackfillService:
    tasks = {}  # 任务字典
    
    def create_task(self, start_date, end_date):
        task_id = str(uuid.uuid4())
        
        # 创建任务记录
        task = {
            'task_id': task_id,
            'start_date': start_date,
            'end_date': end_date,
            'status': 'pending',
            'progress': 0,
            'total_days': 0,
            'completed_days': 0,
            'total_records': 0
        }
        
        self.tasks[task_id] = task
        
        # 启动后台线程
        thread = threading.Thread(
            target=self._execute_backfill,
            args=(task_id,)
        )
        thread.start()
        
        return task_id
    
    def _execute_backfill(self, task_id):
        task = self.tasks[task_id]
        task['status'] = 'running'
        
        try:
            # 获取交易日历
            trade_dates = self._get_trade_dates(
                task['start_date'],
                task['end_date']
            )
            
            task['total_days'] = len(trade_dates)
            
            # 按日期循环获取
            for i, trade_date in enumerate(trade_dates):
                # 检查是否暂停或取消
                if task['status'] in ['paused', 'cancelled']:
                    break
                
                # 获取数据
                data = self._fetch_daily(trade_date)
                
                # 保存数据
                count = self._save_data(data)
                
                # 更新进度
                task['completed_days'] = i + 1
                task['total_records'] += count
                task['progress'] = int((i + 1) / task['total_days'] * 100)
                
                # 限流
                time.sleep(0.2)
            
            if task['status'] == 'running':
                task['status'] = 'completed'
                
        except Exception as e:
            task['status'] = 'failed'
            task['error_message'] = str(e)
```

### 5.2 前端任务页面

```vue
<!-- frontend/src/pages/system/backfill/index.vue -->

<template>
  <div>
    <!-- 创建任务 -->
    <t-card title="创建回补任务">
      <t-form>
        <t-form-item label="开始日期">
          <t-date-picker v-model="startDate" />
        </t-form-item>
        <t-form-item label="结束日期">
          <t-date-picker v-model="endDate" />
        </t-form-item>
        <t-form-item>
          <t-button theme="primary" @click="createTask">
            开始回补
          </t-button>
        </t-form-item>
      </t-form>
    </t-card>

    <!-- 任务列表 -->
    <t-card title="任务列表">
      <t-table :data="taskList" :columns="columns">
        <template #progress="{ row }">
          <t-progress :percentage="row.progress" />
        </template>
        <template #status="{ row }">
          <t-tag :theme="getStatusTheme(row.status)">
            {{ getStatusText(row.status) }}
          </t-tag>
        </template>
        <template #operation="{ row }">
          <t-button 
            v-if="row.status === 'running'"
            theme="warning"
            @click="cancelTask(row.task_id)"
          >
            取消
          </t-button>
        </template>
      </t-table>
    </t-card>
  </div>
</template>
```

---

## 六、实施计划

### Step 1: 数据库准备（5分钟）
- 创建任务表
- 添加到models.py

### Step 2: 后端开发（15分钟）
- 创建system模块
- 实现任务API
- 实现后台执行服务

### Step 3: 前端开发（10分钟）
- 添加路由和菜单
- 创建任务页面
- 实现API调用

### Step 4: 测试验证（5分钟）
- 测试任务创建
- 验证进度更新
- 测试取消功能

---

## 七、预估效果

**用户体验：**
1. 选择时间范围 → 点击"开始回补"
2. 返回任务ID → 自动显示在任务列表
3. 实时看到进度条更新
4. 完成后显示成功状态

**后台效率：**
- 520个交易日 × 0.2秒 = 约2分钟完成API调用
- 数据处理 + 插入 = 约15分钟完成全部
- 用户可随时查看进度