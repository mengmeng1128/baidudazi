"""身份审核 ORM（批次3-4）。

identity_request：学生 / 教师提交的身份认定申请（虚构演示数据），
管理员审核后可标记为 approved / rejected；驳回必须写理由。
本表独立于 user 表，不改变账号可用性（演示版刻意解耦，避免影响登录）。
"""
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class IdentityRequest(Base):
    __tablename__ = "identity_request"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(32), nullable=False, comment="申请账号，演示数据")
    real_name: Mapped[str] = mapped_column(String(32), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False, comment="student / teacher")
    reason: Mapped[str | None] = mapped_column(String(200), comment="申请说明/证明材料说明")
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending", comment="pending / approved / rejected"
    )
    reject_reason: Mapped[str | None] = mapped_column(String(200))
    reviewed_by: Mapped[int | None] = mapped_column(BigInteger)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())