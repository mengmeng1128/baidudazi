"""课程资料 ORM。

教师把课件/教案/试卷等资料放到网盘，在课程下登记"标题 + 类型 + 外链"，学生在课程里点开。
表里只存链接与元信息，不搬文件：云端免费实例没有持久盘，大文件放网盘更稳。
"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class CourseResource(Base):
    __tablename__ = "course_resource"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("course.id"), nullable=False)
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("user.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    kind: Mapped[str] = mapped_column(
        String(16), nullable=False, default="link", comment="ppt/pdf/doc/video/link/other"
    )
    url: Mapped[str] = mapped_column(String(512), nullable=False, comment="网盘或外链地址，http(s)")
    description: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )