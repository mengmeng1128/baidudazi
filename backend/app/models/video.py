"""课程视频 ORM（批次2-3）。

教师上传视频（走 /uploads 拿到地址）后在课程下登记一条记录，学生按已选课观看。
文件本身存 backend/uploads，表里只存相对地址与元信息。
"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class CourseVideo(Base):
    __tablename__ = "course_video"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("course.id"), nullable=False)
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("user.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(128), nullable=False)
    url: Mapped[str] = mapped_column(String(255), nullable=False, comment="形如 /uploads/xxx.mp4")
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    content_type: Mapped[str] = mapped_column(String(64), nullable=False, default="video/mp4")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())