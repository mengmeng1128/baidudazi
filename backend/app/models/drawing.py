"""在线画图作品 ORM（批次2-2）。

学生用画板画完保存为一组笔画（JSON 文本），教师端按课程查看并写评语。
表结构以 scripts/schema.sql 为准（strokes 用 MEDIUMTEXT）。
"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Drawing(Base):
    __tablename__ = "draw_work"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("course.id"), nullable=False)
    student_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("student.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(64), nullable=False)
    strokes: Mapped[str] = mapped_column(Text, nullable=False, comment="笔画 JSON：[{c,w,p:[[x,y],...]}]")
    review: Mapped[str | None] = mapped_column(Text, comment="教师评语")
    reviewed_by: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("user.id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )