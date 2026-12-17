"""密码哈希与 JWT 签发/校验。

约定：
- 密码只用 bcrypt（Cost=12）做单向哈希，任何地方不存明文、不返回哈希。
- JWT 用 HS256，payload: sub(user.id) / role / jti / iat / exp。
- jti 用于登出黑名单：登出时把 jti 写入 token_blacklist，过期后由清理语句删除。
"""
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt

from app.core.config import settings

BCRYPT_ROUNDS = 12
ALGORITHM = "HS256"


def hash_password(raw_password: str) -> str:
    """生成 bcrypt 哈希（60 字符，可直接存入 user.password_hash）。"""
    return bcrypt.hashpw(raw_password.encode("utf-8"), bcrypt.gensalt(rounds=BCRYPT_ROUNDS)).decode("utf-8")


def verify_password(raw_password: str, password_hash: str) -> bool:
    """校验密码；哈希损坏或格式异常一律视为不匹配，不抛异常。"""
    if not raw_password or not password_hash:
        return False
    try:
        return bcrypt.checkpw(raw_password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_access_token(user_id: int, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "jti": uuid.uuid4().hex,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)).timestamp()),
    }
    return jwt.encode(payload, settings.APP_SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """解码并校验签名/过期；失败抛 jwt.PyJWTError，由调用方转成 AppError。"""
    return jwt.decode(token, settings.APP_SECRET_KEY, algorithms=[ALGORITHM])