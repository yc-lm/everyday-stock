#!/usr/bin/env python3
"""手动触发实时数据获取任务"""
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from jobs.tasks.fetch_realtime import FetchRealtimeTask

def main():
    """手动触发任务"""
    print("=" * 50)
    print("手动触发实时数据获取任务")
    print("=" * 50)

    task = FetchRealtimeTask()
    result = task.execute()

    print("\n任务执行结果:")
    print(f"状态: {result['status']}")
    print(f"成功: {result['success_count']}")
    print(f"失败: {result['error_count']}")
    if result.get('log_detail'):
        print(f"详情: {result['log_detail']}")
    if result.get('error_message'):
        print(f"错误: {result['error_message']}")

    print("=" * 50)

if __name__ == "__main__":
    main()