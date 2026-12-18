"""AI 情绪树洞 ORM（批次3-1）。

学生把心事"埋在"树上（按 树干 / 树枝 / 叶尖 三个位置），AI 先回应，
管理员审核通过后本课教师可看到并可以选择介入回复。
表结构以 scripts/schema.sql 为准。
"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, SmallInteger, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MoodWhisper(Base):
    __tablename__ = "mood_whisper"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("course.id"), nullable=False)
    student_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("student.id"), nullable=False)
    branch: Mapped[str] = mapped_column(String(16), nullable=False, default="leaf", comment="trunk / branch / leaf")
    slot: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0, comment="树上挂载位置 0-7")
    mood: Mapped[str] = mapped_column(String(16), nullable=False, default="calm", comment="calm/joy/anxious/sad/angry")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending", comment="pending / approved / rejected"
    )
    reject_reason: Mapped[str | None] = mapped_column(String(128))
    ai_reply: Mapped[str | None] = mapped_column(Text, comment="AI 首轮回应（无 Key 时为模板）")
    teacher_reply: Mapped[str | None] = mapped_column(Text, comment="教师主动介入的回复")
    teacher_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("user.id"))
    reviewed_by: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("user.id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())