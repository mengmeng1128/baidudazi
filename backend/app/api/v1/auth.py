"""认证路由：登录 / 当前用户 / 改密 / 登出。"""
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_payload, get_current_user
from app.core.security import create_access_token
from app.db.session import get_db
from app.models.entities import User
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    UserOut,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/login", response_model=LoginResponse, summary="登录（三角色通用）")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    """校验账号密码，返回 JWT 与用户信息（含 profile_id，供前端区分学生/教师档案）。"""
    user = auth_service.authenticate(db, payload.username, payload.password)
    token = create_access_token(user_id=user.id, role=user.role)
    return LoginResponse(access_token=token, user=auth_service.build_user_out(db, user))


@router.post(
    "/register",
    response_model=LoginResponse,
    status_code=status.HTTP_201_CREATED,
    summary="学生 / 教师自助注册（注册即登录）",
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> LoginResponse:
    """创建账号与对应档案（学生 student / 教师 teacher），密码只存 bcrypt 哈希。

    注册成功直接签发 JWT，前端不必再跳一次登录页。
    """
    user = auth_service.register(db, payload)
    token = create_access_token(user_id=user.id, role=user.role)
    return LoginResponse(access_token=token, user=auth_service.build_user_out(db, user))


@router.get("/me", response_model=UserOut, summary="当前登录用户")
def me(current: User = Depends(get_current_user), db: Session = Depends(get_db)) -> UserOut:
    return auth_service.build_user_out(db, current)


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT, summary="修改密码")
def change_password(
    payload: ChangePasswordRequest,
    current: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    auth_service.change_password(db, current, payload.old_password, payload.new_password)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="登出（token 立即失效）")
def logout(
    payload: dict = Depends(get_current_payload),
    db: Session = Depends(get_db),
) -> Response:
    """把当前 token 的 jti 写入 token_blacklist，此后同一 token 访问任何接口返回 401 TOKEN_REVOKED。

    前端登出时带 token 调本接口（axios 拦截器已自动附加 Authorization）。
    """
    auth_service.revoke_token(db, payload)
    return Response(status_code=status.HTTP_204_NO_CONTENT)