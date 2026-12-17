"""FastAPI 依赖：token 解析 → 黑名单校验 → 当前用户 → 角色校验。

三层隔离：
1) 路由级：require_roles("teacher","admin")；
2) 资源级：业务层校验"这门课是不是你的"（course_service.assert_owner）；
3) 前端：路由前缀守卫（只做体验，不作为安全边界）。
"""
import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.entities import User
from app.repositories import token_repo

bearer_scheme = HTTPBearer(auto_error=False)


def _decode_or_raise(credentials: HTTPAuthorizationCredentials | None) -> dict:
    if credentials is None or not credentials.credentials:
        raise AppError("UNAUTHORIZED", "请先登录", 401)
    try:
        return decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise AppError("TOKEN_EXPIRED", "登录已过期，请重新登录", 401) from None
    except jwt.PyJWTError:
        raise AppError("UNAUTHORIZED", "登录状态无效，请重新登录", 401) from None


def get_current_payload(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> dict:
    """解析并校验 token；已登出的 token（jti 在黑名单）立即拒绝。"""
    payload = _decode_or_raise(credentials)
    jti = payload.get("jti")
    if jti and token_repo.is_revoked(db, jti):
        raise AppError("TOKEN_REVOKED", "该登录已退出，请重新登录", 401)
    return payload


def get_current_user(
    payload: dict = Depends(get_current_payload),
    db: Session = Depends(get_db),
) -> User:
    try:
        user_id = int(payload.get("sub", 0))
    except (TypeError, ValueError):
        raise AppError("UNAUTHORIZED", "登录状态无效，请重新登录", 401) from None

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AppError("UNAUTHORIZED", "账号不存在或已停用", 401)
    return user


def require_roles(*roles: str):
    """用法：user: User = Depends(require_roles("teacher", "admin"))"""

    def _checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise AppError("ROLE_DENIED", "该操作不属于你的角色权限", 403)
        return user

    return _checker