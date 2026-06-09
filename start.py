#!/usr/bin/env python3
"""
一键启动股票项目前后端服务
"""
import os
import subprocess
import sys
import time
import signal
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.absolute()
BACKEND_DIR = PROJECT_ROOT / "backend"
FRONTEND_DIR = PROJECT_ROOT / "frontend"

# 进程列表
processes = []

def cleanup(signum=None, frame=None):
    """清理所有进程"""
    print("\n正在停止所有服务...")
    for proc in processes:
        if proc.poll() is None:  # 如果进程还在运行
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
    print("所有服务已停止")
    sys.exit(0)

def get_backend_port():
    """从配置中读取后端端口"""
    try:
        sys.path.insert(0, str(BACKEND_DIR))
        from app.config import settings
        return settings.server_port
    except Exception:
        return 8002  # 默认端口


def start_backend():
    """启动后端服务（FastAPI）"""
    port = get_backend_port()
    print("[1/2] 启动后端服务...")
    os.chdir(BACKEND_DIR)

    # Windows 使用 python，Linux/Mac 使用 python3
    python_cmd = "python" if sys.platform == "win32" else "python3"

    # 使用 uvicorn 启动 FastAPI
    proc = subprocess.Popen(
        [python_cmd, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", str(port), "--reload"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True
    )
    processes.append(proc)
    print(f"后端服务已启动 (PID: {proc.pid}) - http://127.0.0.1:{port}")
    print(f"API文档: http://127.0.0.1:{port}/docs")
    return proc

def start_frontend():
    """启动前端服务"""
    print("[2/2] 启动前端服务...")
    os.chdir(FRONTEND_DIR)

    # Windows 使用 npm.cmd，Linux/Mac 使用 npm
    npm_cmd = "npm.cmd" if sys.platform == "win32" else "npm"

    proc = subprocess.Popen(
        [npm_cmd, "run", "dev"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True
    )
    processes.append(proc)
    print(f"前端服务已启动 (PID: {proc.pid}) - http://localhost:3006")
    return proc

def monitor_output(proc, name):
    """监控进程输出"""
    try:
        for line in proc.stdout:
            print(f"[{name}] {line.rstrip()}")
    except:
        pass

def main():
    """主函数"""
    print("=" * 50)
    print("启动股票项目前后端服务")
    print("=" * 50)
    print()

    # 注册信号处理
    signal.signal(signal.SIGINT, cleanup)
    signal.signal(signal.SIGTERM, cleanup)
    if sys.platform != "win32":
        signal.signal(signal.SIGQUIT, cleanup)

    # 启动服务
    backend_proc = start_backend()
    port = get_backend_port()
    time.sleep(2)  # 等待后端启动
    frontend_proc = start_frontend()

    print()
    print("=" * 50)
    print("所有服务启动完成！")
    print("=" * 50)
    print(f"后端地址: http://127.0.0.1:{port}")
    print("前端地址: http://localhost:3006")
    print("=" * 50)
    print()
    print("按 Ctrl+C 停止所有服务")
    print()

    # 监控输出（可选）
    try:
        while True:
            # 检查进程状态
            for proc in processes:
                if proc.poll() is not None:
                    print(f"进程 (PID: {proc.pid}) 已退出")
            time.sleep(1)
    except KeyboardInterrupt:
        cleanup()

if __name__ == "__main__":
    main()