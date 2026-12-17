"""数据库会话。

engine 懒连接（首次用到连接池才建连），因此启动不依赖 MySQL 在线。
云部署使用 SQLite 时关闭线程检查（FastAPI 线程池会复用连接）。
"""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

_IS_SQLITE = settings.is_sqlite

engine = create_engine(
    settings.database_url,
    pool_pre_ping=not _IS_SQLITE,
    connect_args={"check_same_thread": False} if _IS_SQLITE else {},
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()