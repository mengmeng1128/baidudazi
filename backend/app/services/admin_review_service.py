"""管理员审核服务（批次3-4）：评论审核（提问 / 讨论的隐藏与恢复）+ 身份审核。

规则：
- 只管理员可用（路由已 require_roles("admin")，服务内再兜底一次）；
- 隐藏 = is_hidden true，课堂列表与讨论列表对学生/教师都不再展示；恢复即置 false；
- 身份申请只处理 pending 的记录（重复审核 409 ALREADY_REVIEWED）；驳回必须写理由（400 REASON_REQUIRED）。
"""
from datetime import datetime

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.classroom import ClassDiscussion, ClassQuestion
from app.models.course import Course
from app.models.entities import Student, User
from app.models.identity import IdentityRequest

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
COMMENT_TYPES = {"question", "discussion"}


def _fmt(value: datetime | None) -> str:
    return value.strftime(TIME_FORMAT) if value else ""


def _assert_admin(user: User) -> None:
    if user.role != "admin":
        raise AppError("ROLE_DENIED", "仅管理员可操作审核", 403)


# ---------- 身份审核 ----------
def _identity_out(row: IdentityRequest) -> dict:
    return {
        "id": row.id,
        "username": row.username,
        "real_name": row.real_name,
        "role": row.role,
        "reason": row.reason,
        "status": row.status,
        "reject_reason": row.reject_reason,
        "created_at": _fmt(row.created_at),
        "reviewed_at": _fmt(row.reviewed_at),
    }


def list_identities(db: Session, user: User, status: str | None = None) -> list[dict]:
    _assert_admin(user)
    stmt = select(IdentityRequest)
    if status:
        if status not in {"pending", "approved", "rejected"}:
            raise AppError("INVALID_STATUS", "状态只能是 pending / approved / rejected", 400)
        stmt = stmt.where(IdentityRequest.status == status)
    rows = db.execute(stmt.order_by(IdentityRequest.created_at.desc(), IdentityRequest.id.desc())).scalars().all()
    return [_identity_out(r) for r in rows]


def review_identity(db: Session, user: User, request_id: int, approve: bool, reason: str | None) -> dict:
    _assert_admin(user)
    row = db.get(IdentityRequest, request_id)
    if row is None:
        raise AppError("NOT_FOUND", "身份申请不存在", 404)
    if row.status != "pending":
        raise AppError("ALREADY_REVIEWED", "该申请已审核过", 409)
    text = (reason or "").strip()
    if not approve and not text:
        raise AppError("REASON_REQUIRED", "驳回必须填写理由", 400)

    row.status = "approved" if approve else "rejected"
    row.reject_reason = None if approve else text
    row.reviewed_by = user.id
    row.reviewed_at = datetime.now()
    db.commit()
    return _identity_out(row)


# ---------- 评论审核 ----------
def _comment_out(kind: str, obj, course_name: str, author_no: str, author_name: str) -> dict:
    return {
        "type": kind,
        "id": obj.id,
        "course_id": obj.course_id,
        "course_name": course_name,
        "author_no": author_no,
        "author_name": author_name,
        "content": obj.content,
        "hidden": bool(obj.is_hidden),
        "created_at": _fmt(obj.created_at),
    }


def list_comments(
    db: Session, user: User, type_: str | None = None, keyword: str | None = None, hidden: bool | None = None
) -> list[dict]:
    _assert_admin(user)
    if type_ and type_ not in COMMENT_TYPES:
        raise AppError("INVALID_TYPE", "type 只能是 question / discussion", 400)

    items: list[dict] = []
    if type_ in (None, "question"):
        stmt = (
            select(ClassQuestion, Course.name, Student.student_no, User.real_name)
            .select_from(ClassQuestion)
            .join(Course, Course.id == ClassQuestion.course_id)
            .join(Student, Student.id == ClassQuestion.student_id)
            .join(User, User.id == Student.user_id)
        )
        if keyword:
            stmt = stmt.where(ClassQuestion.content.like(f"%{keyword}%"))
        if hidden is not None:
            stmt = stmt.where(ClassQuestion.is_hidden == hidden)
        for obj, cname, sno, name in db.execute(stmt).all():
            items.append(_comment_out("question", obj, cname, sno, name))

    if type_ in (None, "discussion"):
        stmt = (
            select(ClassDiscussion, Course.name, User.real_name, User.role)
            .select_from(ClassDiscussion)
            .join(Course, Course.id == ClassDiscussion.course_id)
            .join(User, User.id == ClassDiscussion.user_id)
        )
        if keyword:
            stmt = stmt.where(ClassDiscussion.content.like(f"%{keyword}%"))
        if hidden is not None:
            stmt = stmt.where(ClassDiscussion.is_hidden == hidden)
        for obj, cname, name, role in db.execute(stmt).all():
            # 讨论作者可能是教师（无学号），用角色标注区分
            no = "教师" if role == "teacher" else "学生"
            items.append(_comment_out("discussion", obj, cname, no, name))

    items.sort(key=lambda x: x["created_at"], reverse=True)
    return items


def hide_comment(db: Session, user: User, type_: str, comment_id: int, hidden: bool) -> dict:
    _assert_admin(user)
    if type_ not in COMMENT_TYPES:
        raise AppError("INVALID_TYPE", "type 只能是 question / discussion", 400)
    model = ClassQuestion if type_ == "question" else ClassDiscussion
    obj = db.get(model, comment_id)
    if obj is None:
        raise AppError("NOT_FOUND", "评论不存在", 404)
    obj.is_hidden = bool(hidden)
    db.commit()
    return {"type": type_, "id": comment_id, "hidden": bool(hidden)}