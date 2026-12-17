"""课前预习 ORM 映射（批次1-4）。

教师按课程发布预习任务，学生查看并标记已读；已读记录用于教师端统计完成情况。
表结构以 scripts/schema.sql 为准。
"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Prestudy(Base):
    __tablename__ = "prestudy"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("course.id"), nullable=False)
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("user.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="预习要点/任务说明")
    resource_url: Mapped[str | None] = mapped_column(String(255), comment="参考资料或视频地址，可空")
    deadline: Mapped[datetime | None] = mapped_column(DateTime, comment="建议完成时间，可空")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class PrestudyRead(Base):
    __tablename__ = "prestudy_read"
    __table_args__ = (UniqueConstraint("prestudy_id", "student_id", name="uk_prestudy_read"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    prestudy_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("prestudy.id", ondelete="CASCADE"), nullable=False
    )
    student_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("student.id"), nullable=False)
    read_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())