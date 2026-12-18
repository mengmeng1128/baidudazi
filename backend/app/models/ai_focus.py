"""AI 助教（知识库 / 会话 / 消息）与专注萌宠（会话 / 每日汇总 / 宠物）的 ORM 映射。

对应 D2 后半范围。表结构以 scripts/schema.sql 为准：
- kb_doc / kb_chunk：助教检索源（中文全文索引 + 关键词列）；
- chat_session / chat_message：会话与消息，sources 用 JSON 保存引用切片；
- focus_session / focus_daily_stat / pet：服务端结算口径与成长值。
"""
from datetime import date, datetime

from sqlalchemy import BigInteger, Date, DateTime, ForeignKey, Integer, JSON, SmallInteger, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


# ---------- 知识库 ----------
class KbDoc(Base):
    __tablename__ = "kb_doc"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    doc_type: Mapped[str] = mapped_column(String(16), nullable=False)
    course_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("course.id"))
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("user.id"), nullable=False)
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True, server_default="1")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class KbChunk(Base):
    __tablename__ = "kb_chunk"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    doc_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("kb_doc.id"), nullable=False)
    seq: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    content: Mapped[str] = mapped_column(String(1000), nullable=False)
    keywords: Mapped[str] = mapped_column(String(255), nullable=False, default="", server_default="")
    hit_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


# ---------- 对话 ----------
class ChatSession(Base):
    __tablename__ = "chat_session"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("user.id"), nullable=False)
    scene: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str] = mapped_column(String(64), nullable=False, default="新对话", server_default="新对话")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class ChatMessage(Base):
    __tablename__ = "chat_message"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("chat_session.id"), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    sources: Mapped[list | None] = mapped_column(JSON)
    degraded: Mapped[bool] = mapped_column(nullable=False, default=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


# ---------- 专注 ----------
class FocusSession(Base):
    __tablename__ = "focus_session"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("student.id"), nullable=False)
    planned_minutes: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)
    leave_count: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0, server_default="0")
    away_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    effective_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    earned_points: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="running", server_default="running")
    summary_text: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class FocusDailyStat(Base):
    __tablename__ = "focus_daily_stat"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("student.id"), nullable=False)
    stat_date: Mapped[date] = mapped_column(Date, nullable=False)
    effective_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    session_count: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0, server_default="0")
    points_earned: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    cap_applied: Mapped[bool] = mapped_column(nullable=False, default=False, server_default="0")
    is_checked_in: Mapped[bool] = mapped_column(nullable=False, default=False, server_default="0")
    streak_days: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0, server_default="0")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class Pet(Base):
    __tablename__ = "pet"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("student.id"), nullable=False)
    nickname: Mapped[str] = mapped_column(String(32), nullable=False, default="小专注", server_default="小专注")
    exp: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    stage: Mapped[str] = mapped_column(String(16), nullable=False, default="egg", server_default="egg")
    species: Mapped[str] = mapped_column(String(16), nullable=False, default="dog", server_default="dog")
    outfit: Mapped[str | None] = mapped_column(String(16), comment="穿戴的衣服 code，未穿为 NULL")
    accessories: Mapped[str | None] = mapped_column(
        String(128), comment="配饰，逗号分隔 slot:item，如 hat:beanie,eye:round"
    )
    last_grow_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )