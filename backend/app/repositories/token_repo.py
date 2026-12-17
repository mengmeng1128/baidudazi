"""登出黑名单数据访问。"""
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.auth_token import TokenBlacklist


def revoke(db: Session, jti: str, user_id: int, expires_at: datetime) -> None:
    """写入黑名单；顺带删除已过期记录，避免表无限增长（即"过期自动清"）。"""
    db.execute(delete(TokenBlacklist).where(TokenBlacklist.expires_at < datetime.now()))
    exists = db.scalar(select(TokenBlacklist.id).where(TokenBlacklist.jti == jti).limit(1))
    if exists is None:
        db.add(TokenBlacklist(jti=jti, user_id=user_id, expires_at=expires_at))
    db.commit()


def is_revoked(db: Session, jti: str) -> bool:
    return db.scalar(select(TokenBlacklist.id).where(TokenBlacklist.jti == jti).limit(1)) is not None