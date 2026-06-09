"""配置管理模块"""
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置"""

    # 数据库配置
    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "root"
    db_password: str = "root"
    db_name: str = "instockdb"

    # Tushare Token
    tushare_token: str = ""

    # CORS 配置
    cors_origins: list = ["http://localhost:3006", "http://127.0.0.1:3006"]

    # API 配置
    api_prefix: str = "/api"

    # 服务端口
    server_port: int = 8002

    @property
    def database_url(self) -> str:
        """生成数据库连接 URL"""
        return f"mysql+pymysql://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}?charset=utf8mb4"

    def load_tushare_token(self) -> str:
        """从文件加载 Tushare Token"""
        token_file = Path(__file__).parent.parent / "config" / "tushare_token.txt"
        if token_file.exists():
            return token_file.read_text().strip()
        return ""

    class Config:
        env_file = ".env"


# 全局配置实例
settings = Settings()
settings.tushare_token = settings.load_tushare_token()