"""班级分组与作业分发 ORM（批次3-3）。

- course_class：教师把课程内的在选学生分成若干组（如「1 班」「实验班」），用于按组发作业；
- course_class_member：班级成员（必须同时是该课在选学生，由服务层校验）；
- assignment_target：作业的分发目标班级；某作业没有任何 target 记录 = 对全课学生可见。
"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class CourseClass(Base):
    __tablename__ = "course_class"
    __table_args__ = (UniqueConstraint("course_id", "name", name="uk_course_class_name"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("course.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(32), nullable=False, comment="班级分组名，如 1 班 / 实验班")
    note: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("user.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class CourseClassMember(Base):
    __tablename__ = "course_class_member"
    __table_args__ = (UniqueConstraint("class_id", "student_id", name="uk_class_student"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    class_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("course_class.id", ondelete="CASCADE"), nullable=False
    )
    student_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("student.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class AssignmentTarget(Base):
    __tablename__ = "assignment_target"
    __table_args__ = (UniqueConstraint("assignment_id", "class_id", name="uk_assignment_class"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    assignment_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("assignment.id", ondelete="CASCADE"), nullable=False
    )
    class_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("course_class.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())