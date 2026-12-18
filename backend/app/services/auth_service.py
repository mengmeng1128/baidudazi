"""认证业务逻辑。

安全约定：
- 登录失败统一返回"用户名或密码错误"，不暴露账号是否存在；
- 停用账号与登录失败返回同一状态码，避免探测；
- 任何返回值都不包含 password_hash。
"""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import hash_password, verify_password
from app.models.entities import Dept, Major, Student, Teacher, User
from app.repositories import token_repo, user_repo
from app.schemas.auth import RegisterRequest, UserOut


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


def register(db: Session, payload: RegisterRequest) -> User:
    """自助注册：一次事务里建 user 与其档案；管理员角色拒绝，避免演示环境被自建管理员。

    校验顺序：角色 → 账号唯一 → 档案必填项 → 档案外键存在 → 学号/工号唯一。
    """
    role = payload.role.strip()
    if role not in {"student", "teacher"}:
        raise AppError("ROLE_NOT_ALLOWED", "只支持学生或教师注册，管理员账号由教务统一发放", 403)

    username = payload.username.strip()
    real_name = payload.real_name.strip()
    if user_repo.get_by_username(db, username) is not None:
        raise AppError("USERNAME_TAKEN", "该学号/工号已被注册，请直接登录", 409)

    if role == "student":
        class_name = (payload.class_name or "").strip()
        if payload.major_id is None or payload.grade_year is None or not class_name:
            raise AppError("PROFILE_INCOMPLETE", "学生注册需要选择专业、填写入学年份和班级", 400)
        if db.get(Major, payload.major_id) is None:
            raise AppError("NOT_FOUND", "所选专业不存在，请刷新页面重选", 404)
        if db.scalar(select(Student.id).where(Student.student_no == username)) is not None:
            raise AppError("STUDENT_NO_TAKEN", "该学号已有学生档案，请直接登录", 409)
    else:
        if payload.dept_id is None:
            raise AppError("PROFILE_INCOMPLETE", "教师注册需要选择所属院系", 400)
        if db.get(Dept, payload.dept_id) is None:
            raise AppError("NOT_FOUND", "所选院系不存在，请刷新页面重选", 404)
        if db.scalar(select(Teacher.id).where(Teacher.teacher_no == username)) is not None:
            raise AppError("TEACHER_NO_TAKEN", "该工号已有教师档案，请直接登录", 409)

    user = User(
        username=username,
        password_hash=hash_password(payload.password),
        real_name=real_name,
        role=role,
        email=(payload.email or "").strip() or None,
        is_active=True,
    )
    db.add(user)
    db.flush()  # 拿到自增主键，供档案外键使用；同一事务内提交

    if role == "student":
        db.add(
            Student(
                user_id=user.id,
                student_no=username,
                major_id=payload.major_id,
                grade_year=payload.grade_year,
                class_name=(payload.class_name or "").strip(),
            )
        )
    else:
        db.add(
            Teacher(
                user_id=user.id,
                teacher_no=username,
                dept_id=payload.dept_id,
                title=(payload.title or "讲师").strip() or "讲师",
            )
        )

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