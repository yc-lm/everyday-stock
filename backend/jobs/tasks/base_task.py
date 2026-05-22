"""定时任务基类"""
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.job_log import JobLog

logger = logging.getLogger(__name__)


class BaseTask(ABC):
    """定时任务基类"""

    def __init__(self, name: str, job_type: str):
        """
        初始化任务

        :param name: 任务名称
        :param job_type: 任务类型
        """
        self.name = name
        self.job_type = job_type

    def execute(self) -> dict:
        """
        执行任务并记录日志到cn_job_logs表

        :return: 执行结果字典
        """
        # 创建数据库会话
        db = SessionLocal()

        # 创建日志记录
        log_entry = JobLog(
            job_name=self.name,
            job_type=self.job_type,
            start_time=datetime.now(),
            status="running"
        )
        db.add(log_entry)
        db.commit()

        logger.info(f"开始执行任务: {self.name}")

        result = {
            "status": "success",
            "success_count": 0,
            "error_count": 0,
            "error_message": None,
            "log_detail": ""
        }

        try:
            # 执行具体任务逻辑
            task_result = self.run(db)

            # 更新结果
            result["success_count"] = task_result.get("success_count", 0)
            result["error_count"] = task_result.get("error_count", 0)
            result["log_detail"] = task_result.get("log_detail", "")
            result["status"] = "success"

            logger.info(f"任务 {self.name} 执行成功: 成功 {result['success_count']} 条，失败 {result['error_count']} 条")

        except Exception as e:
            # 任务执行失败
            result["status"] = "failed"
            result["error_message"] = str(e)
            logger.error(f"任务 {self.name} 执行失败: {e}", exc_info=True)

        finally:
            # 更新日志记录
            log_entry.end_time = datetime.now()
            log_entry.duration = (log_entry.end_time - log_entry.start_time).total_seconds()
            log_entry.status = result["status"]
            log_entry.success_count = result["success_count"]
            log_entry.error_count = result["error_count"]
            log_entry.error_message = result["error_message"]
            log_entry.log_detail = result["log_detail"]

            db.commit()
            db.close()

        return result

    @abstractmethod
    def run(self, db: Session) -> dict:
        """
        执行具体任务逻辑（由子类实现）

        :param db: 数据库会话
        :return: 任务执行结果字典
        """
        pass