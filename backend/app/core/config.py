"""应用配置：全部来自环境变量 / backend/.env，代码中不出现任何密钥。"""
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ 目录（本文件位于 backend/app/core/config.py）
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # 绝对路径放在最后 => 优先级最高：无论从仓库根还是 backend/ 启动，都读同一份 backend/.env
        env_file=(".env", "../.env", str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # 应用
    APP_ENV: str = "dev"
    APP_SECRET_KEY: str = "dev-only-change-me"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    LOGIN_SHOW_DEMO_ACCOUNTS: bool = True

    # 数据库
    # DB_URL 优先级最高：云部署传 sqlite:///./data/app.db；本地留空则走下方 MySQL 参数
    DB_URL: str = ""
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = ""
    DB_NAME: str = "ai_edu_jw"

    # AI 助教（留空 => degraded 降级模式，功能仍可用）
    DEEPSEEK_API_KEY: str = ""
    AI_MODEL: str = "deepseek-chat"
    AI_TIMEOUT_SECONDS: int = 8

    # 跨域
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def database_url(self) -> str:
        # 云部署（无需数据库账号）走 SQLite；本地演示继续用 MySQL，业务代码同一套
        if self.DB_URL.strip():
            url = self.DB_URL.strip()
            if url.startswith("sqlite:///") and not url.startswith("sqlite:////"):
                # 相对路径统一落到 backend/ 下，避免不同启动目录导致库文件位置漂移
                name = url.replace("sqlite:///", "", 1).lstrip("./")
                return f"sqlite:///{(BACKEND_DIR / name).as_posix()}"
            return url
        pwd = quote_plus(self.DB_PASSWORD)
        return (
            f"mysql+pymysql://{self.DB_USER}:{pwd}@{self.DB_HOST}:{self.DB_PORT}"
            f"/{self.DB_NAME}?charset=utf8mb4"
        )

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def ai_enabled(self) -> bool:
        return bool(self.DEEPSEEK_API_KEY.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()