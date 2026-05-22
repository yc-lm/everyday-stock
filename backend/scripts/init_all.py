#!/usr/bin/env python
"""
项目一键初始化脚本
按顺序执行：股票基础信息 → 当日数据 → 近30天历史数据

用法: python scripts/init_all.py
"""
import os
import sys
import subprocess
from datetime import date, timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_script(script_path: str, description: str) -> bool:
    """
    运行脚本并返回是否成功

    :param script_path: 脚本路径
    :param description: 步骤描述
    :return: 是否成功
    """
    print(f"\n{'='*50}")
    print(f"步骤: {description}")
    print(f"脚本: {script_path}")
    print(f"{'='*50}\n")

    try:
        # 计算近30天日期范围
        end_date = date.today()
        start_date = end_date - timedelta(days=30)
        date_args = [
            start_date.strftime('%Y-%m-%d'),
            end_date.strftime('%Y-%m-%d')
        ]

        result = subprocess.run(
            ['python', script_path, *date_args] if 'fetch_history' in script_path else ['python', script_path],
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            timeout=3600  # 1小时超时
        )

        # 输出脚本日志
        if result.stdout:
            print(result.stdout)

        if result.returncode != 0:
            print(f"错误: {result.stderr}")
            return False

        print(f"\n✓ {description} 完成")
        return True

    except subprocess.TimeoutExpired:
        print(f"错误: 脚本执行超时")
        return False
    except Exception as e:
        print(f"错误: {e}")
        return False


def main():
    """主函数：一键初始化"""
    print("=" * 60)
    print("        股票数据系统 - 一键初始化")
    print("=" * 60)
    print(f"开始时间: {date.today()}")
    print()

    steps = [
        {
            'script': os.path.join(BASE_DIR, 'scripts', 'fetch_stock_basic.py'),
            'description': '初始化股票基础信息',
            'required': True,  # 必须成功
        },
        {
            'script': os.path.join(BASE_DIR, 'scripts', 'fetch_realtime.py'),
            'description': '初始化当日数据',
            'required': True,
        },
        {
            'script': os.path.join(BASE_DIR, 'scripts', 'fetch_history.py'),
            'description': '初始化近30天历史数据',
            'required': False,  # 可选（耗时较长）
        },
    ]

    success_count = 0
    failed_steps = []

    for i, step in enumerate(steps, 1):
        print(f"\n[{i}/{len(steps)}] {step['description']}")

        if run_script(step['script'], step['description']):
            success_count += 1
        else:
            failed_steps.append(step['description'])
            if step['required']:
                print(f"\n⚠ 必要步骤失败，终止初始化")
                break
            else:
                print(f"\n⚠ 可选步骤失败，继续执行")

    # 输出总结
    print("\n" + "=" * 60)
    print("        初始化完成")
    print("=" * 60)
    print(f"成功步骤: {success_count}/{len(steps)}")

    if failed_steps:
        print(f"失败步骤: {', '.join(failed_steps)}")
        print("\n建议:")
        if '初始化股票基础信息' in failed_steps:
            print("  - stock_basic 接口限制1次/小时，请等待后重试")
        if '初始化当日数据' in failed_steps:
            print("  - 检查 Tushare Token 是否有效")
        if '初始化近30天历史数据' in failed_steps:
            print("  - 历史数据获取耗时较长，可单独执行")
    else:
        print("\n✓ 所有步骤执行成功！")
        print("\n下一步:")
        print("  1. 启动服务: python manage.py runserver")
        print("  2. 访问 Admin: http://localhost:8000/admin/")

    print("=" * 60)


if __name__ == '__main__':
    main()