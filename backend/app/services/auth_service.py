"""认证业务逻辑。

安全约定：
- 登录失败统一返回"用户名或密码错误"，不暴露账号是否存在；
- 停用账号与登录失败返回同一状态码，避免探测；
- 任何返回值都不包含 password_hash。
"""
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import hash_password, verify_password
from app.models.entities import User
from app.repositories import token_repo, user_repo
from app.schemas.auth import UserOut


def authenticate(db: Session, username: str, password: str) -> User:
    user = user_repo.get_by_username(db, username.strip())
    if user is None or not verify_password(password, user.password_hash):
        raise AppError("UNAUTHORIZED", "用户名或密码错误", 401)
    if not user.is_active:
        raise AppError("UNAUTHORIZED", "账号已停用，请联系教务管理员", 401)

    user.last_login_at = datetime.now()
    db.commit()
    db.refresh(user)
    return user


def build_user_out(db: Session, user: User) -> UserOut:
    profile_id: int | None = None
    if user.role == "student":
        profile_id = user_repo.get_student_profile_id(db, user.id)
    elif user.role == "teacher":
        profile_id = user_repo.get_teacher_profile_id(db, user.id)

    return UserOut(
        id=user.id,
        username=user.username,
        real_name=user.real_name,
        role=user.role,
        profile_id=profile_id,
    )


def change_password(db: Session, user: User, old_password: str, new_password: str) -> None:
    if not verify_password(old_password, user.password_hash):
        raise AppError("OLD_PASSWORD_MISMATCH", "原密码不正确", 400)
    if old_password == new_password:
        raise AppError("SAME_PASSWORD", "新密码不能与原密码相同", 400)

    user.password_hash = hash_password(new_password)
    db.commit()


def revoke_token(db: Session, payload: dict) -> None:
    """登出：把当前 token 的 jti 写入黑名单，过期时间与 token 的 exp 一致。

    token_blacklist 由 repositoritories/token_repo 在写入时顺带清理过期记录。
    """
    jti = payload.get("jti")
    exp = payload.get("exp")
    if not jti or not exp:
        # 签发逻辑保证存在 jti/exp；缺失时按"仅前端清 token"处理，不阻断登出
        return
    token_repo.revoke(
        db,
        jti=str(jti),
        user_id=int(payload.get("sub", 0) or 0),
        expires_at=datetime.fromtimestamp(int(exp)),
    )