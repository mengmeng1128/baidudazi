"""SQLite 初始化（云部署用，幂等）：按 ORM 元数据建表 + 灌虚构种子。

用法：
    DB_URL=sqlite:///./data/app.db python scripts/init_sqlite.py

说明：
- 本地 / 答辩仍用 MySQL + scripts/setup_db.py（schema.sql 为准）；
- 云部署免数据库账号，用 SQLite 跑同一套业务代码，演示数据完全一致（虚构）。
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(ROOT / "scripts"))

from sqlalchemy import BigInteger, event  # noqa: E402
from sqlalchemy.ext.compiler import compiles  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import engine  # noqa: E402


@compiles(BigInteger, "sqlite")
def _bigint_as_integer(type_, compiler, **kw):  # noqa: ANN001
    """SQLite 只有 `INTEGER PRIMARY KEY` 才会自增，BIGINT 不会 —— 建表时降级为 INTEGER。

    只影响 SQLite 建表语句；MySQL 版本仍按 BIGINT UNSIGNED（schema.sql）执行。
    """
    return "INTEGER"


if settings.is_sqlite:

    @event.listens_for(engine, "connect")
    def _register_sqlite_functions(dbapi_conn, _record):  # noqa: ANN001
        """补齐 SQLite 缺的 MySQL 函数：种子数据里用到 NOW()。"""
        dbapi_conn.create_function("NOW", 0, lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


# 逐个导入模型，保证 Base.metadata 里有全部表（漏一个就会少一张表）
import app.models.ai_focus  # noqa: E402,F401
import app.models.auth_token  # noqa: E402,F401
import app.models.class_group  # noqa: E402,F401
import app.models.classroom  # noqa: E402,F401
import app.models.course  # noqa: E402,F401
import app.models.drawing  # noqa: E402,F401
import app.models.entities  # noqa: E402,F401
import app.models.identity  # noqa: E402,F401
import app.models.mood  # noqa: E402,F401
import app.models.prestudy  # noqa: E402,F401
import app.models.resource  # noqa: E402,F401
import app.models.teaching  # noqa: E402,F401
import app.models.video  # noqa: E402,F401


def main() -> None:
    if not settings.is_sqlite:
        print("[init] 当前连接不是 SQLite，跳过（MySQL 请用 scripts/setup_db.py --reset）")
        return

    data_dir = BACKEND / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    print(f"[init] 数据库：{settings.database_url}")

    Base.metadata.create_all(engine)
    print(f"[init] 建表完成：{len(Base.metadata.tables)} 张（来自 ORM 元数据）")

    # notice 是唯一"只存在于 schema.sql、没有 ORM 模型"的表（前端暂未使用公告接口），
    # 但种子数据会写入它，因此这里按 schema.sql 的字段补建一次（幂等）。
    with engine.begin() as conn:
        conn.exec_driver_sql(
            """
            CREATE TABLE IF NOT EXISTS notice (
              id           INTEGER PRIMARY KEY AUTOINCREMENT,
              title        VARCHAR(128) NOT NULL,
              content      TEXT NOT NULL,
              publisher_id INTEGER NOT NULL,
              target_role  VARCHAR(16) NOT NULL DEFAULT 'all',
              is_pinned    INTEGER NOT NULL DEFAULT 0,
              created_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
    print("[init] notice 表就绪")

    import seed as seed_module  # scripts/seed.py

    seed_module.seed(reset=False)

    # 演示扩展数据（班级提问/讨论、课程分组、身份申请）：幂等补一次
    from app.db.session import SessionLocal

    from seed_extras import run_extras

    db = SessionLocal()
    try:
        run_extras(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()