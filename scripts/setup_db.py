"""一键初始化数据库：建库 + 建表（21 张）+ 灌种子。

用法（任意目录均可，凭据自动读 backend/.env）：
    backend/.venv/Scripts/python.exe scripts/setup_db.py
    backend/.venv/Scripts/python.exe scripts/setup_db.py --reset   # 清空业务表后重灌

安全约定：只读 .env，不打印密码；建表语句里已存在错误（ER_TABLE_EXISTS）跳过，可重复执行。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(SCRIPTS_DIR))

import pymysql  # noqa: E402

from app.core.config import settings  # noqa: E402

ER_TABLE_EXISTS = 1050


def split_statements(sql_text: str) -> list[str]:
    """按分号切分 SQL（schema.sql 无存储过程、无含分号的字符串字面量）。"""
    lines = [ln for ln in sql_text.splitlines() if not ln.strip().startswith("--")]
    return [s.strip() for s in "\n".join(lines).split(";") if s.strip()]


def ensure_column(conn, db_name: str, table: str, column: str, ddl: str) -> None:
    """幂等补列：已建好的库也能跟上新的建表设计（MySQL 没有 ADD COLUMN IF NOT EXISTS）。"""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) FROM information_schema.columns "
            "WHERE table_schema = %s AND table_name = %s AND column_name = %s",
            (db_name, table, column),
        )
        exists = cur.fetchone()[0]
        if not exists:
            cur.execute(ddl)
            print(f"[setup] 迁移：{table}.{column} 已补齐")


def main() -> None:
    parser = argparse.ArgumentParser(description="建库建表并灌入虚构种子数据")
    parser.add_argument("--reset", action="store_true", help="清空业务表后重灌种子")
    args = parser.parse_args()

    if not settings.DB_PASSWORD:
        print("[setup] backend/.env 中 DB_PASSWORD 为空。")
        print("        先执行：cp .env.example backend/.env，然后把 DB_PASSWORD 填成你的 MySQL 密码")
        raise SystemExit(1)

    schema_path = SCRIPTS_DIR / "schema.sql"
    statements = split_statements(schema_path.read_text(encoding="utf-8"))

    print(f"[setup] 连接 MySQL {settings.DB_USER}@{settings.DB_HOST}:{settings.DB_PORT} ...")
    conn = pymysql.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        charset="utf8mb4",
        autocommit=True,
    )
    try:
        executed = skipped = 0
        with conn.cursor() as cur:
            for stmt in statements:
                try:
                    cur.execute(stmt)
                    executed += 1
                except pymysql.err.OperationalError as exc:
                    if exc.args and exc.args[0] == ER_TABLE_EXISTS:
                        skipped += 1
                        continue
                    raise
        print(f"[setup] 建库建表完成：执行 {executed} 条，跳过已存在 {skipped} 条（库 {settings.DB_NAME}）")

        # 增量列（D1 下午新增：课程上课时间地点，展示用，不做排课算法）
        ensure_column(
            conn,
            settings.DB_NAME,
            "course",
            "schedule_text",
            "ALTER TABLE course ADD COLUMN schedule_text VARCHAR(64) NULL "
            "COMMENT '上课时间地点（展示用）' AFTER description",
        )

        # 增量列（批次1-2：萌宠种类与衣服）
        ensure_column(
            conn,
            settings.DB_NAME,
            "pet",
            "species",
            "ALTER TABLE pet ADD COLUMN species VARCHAR(16) NOT NULL DEFAULT 'dog' "
            "COMMENT '萌宠种类：dog/cat/sheep' AFTER stage",
        )
        ensure_column(
            conn,
            settings.DB_NAME,
            "pet",
            "outfit",
            "ALTER TABLE pet ADD COLUMN outfit VARCHAR(16) NULL "
            "COMMENT '穿戴的衣服 code，未穿为 NULL' AFTER species",
        )
        ensure_column(
            conn,
            settings.DB_NAME,
            "pet",
            "accessories",
            "ALTER TABLE pet ADD COLUMN accessories VARCHAR(128) NULL "
            "COMMENT '配饰，逗号分隔 slot:item，如 hat:beanie,eye:round' AFTER outfit",
        )

        # 增量列（3D 树洞：心事放下后变成天上的星）
        ensure_column(
            conn,
            settings.DB_NAME,
            "mood_whisper",
            "is_resolved",
            "ALTER TABLE mood_whisper ADD COLUMN is_resolved TINYINT(1) NOT NULL DEFAULT 0 "
            "COMMENT '心事是否已放下（1=已变成星星）' AFTER reviewed_at",
        )
        ensure_column(
            conn,
            settings.DB_NAME,
            "mood_whisper",
            "star_color",
            "ALTER TABLE mood_whisper ADD COLUMN star_color VARCHAR(16) NULL "
            "COMMENT '星星颜色 #RRGGBB，未放下为空' AFTER is_resolved",
        )
        ensure_column(
            conn,
            settings.DB_NAME,
            "mood_whisper",
            "star_pos",
            "ALTER TABLE mood_whisper ADD COLUMN star_pos VARCHAR(32) NULL "
            "COMMENT '星星在天上的位置 az:alt，未放下为空' AFTER star_color",
        )
        ensure_column(
            conn,
            settings.DB_NAME,
            "mood_whisper",
            "resolved_at",
            "ALTER TABLE mood_whisper ADD COLUMN resolved_at DATETIME NULL "
            "COMMENT '放下的时间，只记一次' AFTER star_pos",
        )
    finally:
        conn.close()

    # 复用 seed.py 的数据定义，避免两套种子
    import seed as seed_module  # noqa: E402

    seed_module.seed(reset=args.reset)


if __name__ == "__main__":
    main()