"""ORM 映射（D1 范围）：dept / major / user / student / teacher。

表结构唯一来源是 scripts/schema.sql；本文件只做映射，不建表。
课程/作业/成绩/AI/专注等表在 D1 下午至 D2 增量补齐。
"""
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, SmallInteger, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Dept(Base):
    __tablename__ = "dept"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(16), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    majors: Mapped[list["Major"]] = relationship(back_populates="dept")


class Major(Base):
    __tablename__ = "major"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    dept_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("dept.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(16), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    dept: Mapped[Dept] = relationship(back_populates="majors")
    students: Mapped[list["Student"]] = relationship(back_populates="major")


class User(Base):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(60), nullable=False)
    real_name: Mapped[str] = mapped_column(String(32), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    email: Mapped[str | None] = mapped_column(String(64))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    student: Mapped["Student | None"] = relationship(back_populates="user", uselist=False)
    teacher: Mapped["Teacher | None"] = relationship(back_populates="user", uselist=False)


class Student(Base):
    __tablename__ = "student"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("user.id"), nullable=False, unique=True)
    student_no: Mapped[str] = mapped_column(String(16), nullable=False, unique=True)
    major_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("major.id"), nullable=False)
    grade_year: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    class_name: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    user: Mapped[User] = relationship(back_populates="student")
    major: Mapped[Major] = relationship(back_populates="students")


class Teacher(Base):
    __tablename__ = "teacher"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("user.id"), nullable=False, unique=True)
    teacher_no: Mapped[str] = mapped_column(String(16), nullable=False, unique=True)
    dept_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("dept.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(16), nullable=False, server_default="讲师")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    user: Mapped[User] = relationship(back_populates="teacher")
    dept: Mapped[Dept] = relationship()