"""班级空间 ORM：签到 / 点名 / 提问 / 讨论（批次2-1）。

空间以课程为单位：成员 = 该课程在选学生（enrollment.status='selected'），
不另建班级实体，避免与教务课程体系重复。
"""
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ClassCheckin(Base):
    __tablename__ = "class_checkin"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("course.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(64), nullable=False, default="课堂签到")
    code: Mapped[str] = mapped_column(String(8), nullable=False, comment="4 位签到码，课堂口头公布")
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("user.id"), nullable=False)
    opened_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    closes_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class ClassCheckinRecord(Base):
    __tablename__ = "class_checkin_record"
    __table_args__ = (UniqueConstraint("checkin_id", "student_id", name="uk_checkin_student"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    checkin_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("class_checkin.id", ondelete="CASCADE"), nullable=False
    )
    student_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("student.id"), nullable=False)
    checked_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class ClassRollcall(Base):
    __tablename__ = "class_rollcall"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("course.id"), nullable=False)
    student_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("student.id"), nullable=False)
    result: Mapped[str] = mapped_column(String(16), nullable=False, comment="present / absent / late")
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("user.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class ClassQuestion(Base):
    __tablename__ = "class_question"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("course.id"), nullable=False)
    student_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("student.id"), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open", comment="open / answered")
    answer: Mapped[str | None] = mapped_column(Text)
    answered_by: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("user.id"))
    answered_at: Mapped[datetime | None] = mapped_column(DateTime)
    is_hidden: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="管理员审核：true=隐藏，学生端不再展示"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class ClassDiscussion(Base):
    __tablename__ = "class_discussion"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("course.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("user.id"), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_hidden: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, comment="管理员审核：true=隐藏，学生端不再展示"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())