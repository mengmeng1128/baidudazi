"""课程 / 审核 / 选课的 ORM 映射（D1 下午范围）。

表结构以 scripts/schema.sql 为准。`course.schedule_text` 是展示用上课时间地点文本
（不做排课算法），由 scripts/setup_db.py 的 ensure_column 兼容已建好的库。
"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Numeric, SmallInteger, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Course(Base):
    __tablename__ = "course"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    dept_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("dept.id"), nullable=False)
    teacher_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("teacher.id"), nullable=False)
    semester: Mapped[str] = mapped_column(String(16), nullable=False)
    credit: Mapped[float] = mapped_column(Numeric(3, 1), nullable=False)
    hours: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    capacity: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=40)
    description: Mapped[str | None] = mapped_column(Text)
    schedule_text: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft")
    reject_reason: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class CourseAudit(Base):
    __tablename__ = "course_audit"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("course.id"), nullable=False)
    auditor_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("user.id"), nullable=False)
    action: Mapped[str] = mapped_column(String(16), nullable=False)
    remark: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class Enrollment(Base):
    __tablename__ = "enrollment"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("course.id"), nullable=False)
    student_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("student.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="selected")
    selected_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    dropped_at: Mapped[datetime | None] = mapped_column(DateTime)

    course: Mapped[Course] = relationship()