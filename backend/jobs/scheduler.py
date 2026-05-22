"""任务调度器"""
import logging
import yaml
from pathlib import Path
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from jobs.tasks.fetch_daily_basic import FetchDailyBasicTask
from jobs.tasks.fetch_realtime import FetchRealtimeTask

logger = logging.getLogger(__name__)


class JobScheduler:
    """任务调度器"""

    def __init__(self):
        """初始化调度器"""
        self.scheduler = BackgroundScheduler()
        self.config_path = Path(__file__).parent / "jobs_config.yaml"
        self.jobs = {}  # 存储任务实例

    def load_config(self) -> dict:
        """
        加载任务配置文件

        :return: 配置字典
        """
        if not self.config_path.exists():
            logger.warning(f"配置文件不存在: {self.config_path}")
            return {}

        with open(self.config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        logger.info(f"加载任务配置: {self.config_path}")
        return config.get('jobs', [])

    def create_task(self, job_config: dict):
        """
        根据配置创建任务实例

        :param job_config: 任务配置
        :return: 任务实例
        """
        task_type = job_config.get('type')

        if task_type == 'basic':
            return FetchDailyBasicTask()
        elif task_type == 'realtime':
            return FetchRealtimeTask()
        else:
            logger.warning(f"未知的任务类型: {task_type}")
            return None

    def add_job(self, job_config: dict):
        """
        添加定时任务

        :param job_config: 任务配置
        """
        name = job_config.get('name')
        cron = job_config.get('cron')
        enabled = job_config.get('enabled', True)

        if not enabled:
            logger.info(f"任务 {name} 已禁用，跳过")
            return

        # 创建任务实例
        task = self.create_task(job_config)
        if not task:
            return

        # 添加定时任务
        try:
            trigger = CronTrigger.from_crontab(cron)
            job_id = self.scheduler.add_job(
                task.execute,
                trigger=trigger,
                id=name,
                name=job_config.get('description', name),
                misfire_grace_time=3600  # 错过执行时间的宽容时间（1小时）
            )

            self.jobs[name] = task
            logger.info(f"添加定时任务: {name}, cron: {cron}, 下次执行时间: {job_id.next_run_time}")

        except Exception as e:
            logger.error(f"添加任务 {name} 失败: {e}")

    def start(self):
        """启动调度器"""
        # 加载配置
        jobs_config = self.load_config()

        if not jobs_config:
            logger.warning("没有找到任务配置")
            return

        # 添加所有任务
        for job_config in jobs_config:
            self.add_job(job_config)

        # 启动调度器
        self.scheduler.start()
        logger.info(f"任务调度器已启动，共 {len(self.jobs)} 个任务")

        # 打印所有任务的下次执行时间
        for job in self.scheduler.get_jobs():
            logger.info(f"任务 {job.id} 下次执行时间: {job.next_run_time}")

    def stop(self):
        """停止调度器"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("任务调度器已停止")

    def get_jobs(self):
        """
        获取所有任务列表

        :return: 任务列表
        """
        return self.scheduler.get_jobs()