"""课程资料业务逻辑。

规则：
- 只登记「标题 + 类型 + 外链 + 说明」，不搬文件：云端免费实例没有持久盘，大文件放网盘更稳；
- 外链必须是 http(s)，避免登记 js/本地路径；
- 教师只能动自己任课的课程（复用 assert_owner），学生必须已选课；管理员只读；
- 支持批量登记（老师整包资源一次导入，最多 50 条）。
"""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.course import Course, Enrollment
from app.models.entities import User
from app.models.resource import CourseResource
from app.repositories import course_repo, user_repo
from app.services import course_service

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
ACTIVE_ENROLLMENT = "selected"
MAX_LIST = 100
BULK_MAX = 50
KINDS = {"ppt", "pdf", "doc", "video", "link", "other"}
DEFAULT_KIND = "link"


def _fmt(value: datetime | None) -> str:
    return value.strftime(TIME_FORMAT) if value else ""


def _student_id(db: Session, user: User) -> int:
    sid = user_repo.get_student_profile_id(db, user.id)
    if sid is None:
        raise AppError("FORBIDDEN", "当前账号没有学生档案", 403)
    return sid


def _course(db: Session, course_id: int) -> Course:
    course = course_repo.get_course(db, course_id)
    if course is None:
        raise AppError("NOT_FOUND", "课程不存在", 404)
    return course


def _enrolled(db: Session, student_id: int, course_id: int) -> bool:
    row = db.execute(
        select(Enrollment.id).where(
            Enrollment.student_id == student_id,
            Enrollment.course_id == course_id,
            Enrollment.status == ACTIVE_ENROLLMENT,
        )
    ).first()
    return row is not None


def _normalize_kind(kind: str | None) -> str:
    value = (kind or DEFAULT_KIND).strip().lower()
    if value not in KINDS:
        raise AppError("INVALID_RESOURCE_KIND", f"类型只能是 {'/'.join(sorted(KINDS))}", 400)
    return value


def _normalize_url(url: str) -> str:
    value = (url or "").strip()
    if not (value.startswith("http://") or value.startswith("https://")):
        raise AppError("INVALID_RESOURCE_URL", "资料链接必须以 http:// 或 https:// 开头", 400)
    return value


def _to_out(obj: CourseResource, course_name: str, author_name: str) -> dict:
    return {
        "id": obj.id,
        "course_id": obj.course_id,
        "course_name": course_name,
        "title": obj.title,
        "kind": obj.kind,
        "url": obj.url,
        "description": obj.description or "",
        "created_at": _fmt(obj.created_at),
        "author_name": author_name,
    }


def _author_name(db: Session, user_id: int) -> str:
    user = db.get(User, user_id)
    return user.real_name if user else ""


def _assert_can_read(db: Session, user: User, course: Course, course_id: int) -> None:
    if user.role == "admin":
        return
    if user.role == "student":
        sid = _student_id(db, user)
        if not _enrolled(db, sid, course_id):
            raise AppError("NOT_ENROLLED", "还没选这门课，看不到课程资料", 403)
        return
    course_service.assert_owner(db, user, course)


def _assert_can_write(db: Session, user: User, course: Course) -> None:
    if user.role != "teacher":
        raise AppError("FORBIDDEN", "只有任课教师可以维护课程资料", 403)
    course_service.assert_owner(db, user, course)


def list_resources(db: Session, user: User, course_id: int) -> list[dict]:
    course = _course(db, course_id)
    _assert_can_read(db, user, course, course_id)
    rows = db.execute(
        select(CourseResource, User.real_name)
        .join(User, User.id == CourseResource.created_by)
        .where(CourseResource.course_id == course_id)
        .order_by(CourseResource.created_at.desc(), CourseResource.id.desc())
        .limit(MAX_LIST)
    ).all()
    return [_to_out(obj, course.name, name) for obj, name in rows]


def create_resource(db: Session, user: User, course_id: int, payload) -> dict:
    course = _course(db, course_id)
    _assert_can_write(db, user, course)
    obj = CourseResource(
        course_id=course_id,
        created_by=user.id,
        title=payload.title.strip(),
        kind=_normalize_kind(payload.kind),
        url=_normalize_url(payload.url),
        description=(payload.description or "").strip() or None,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return _to_out(obj, course.name, user.real_name)


def bulk_create(db: Session, user: User, course_id: int, items) -> list[dict]:
    course = _course(db, course_id)
    _assert_can_write(db, user, course)
    if len(items) > BULK_MAX:
        raise AppError("BULK_TOO_LARGE", f"一次最多导入 {BULK_MAX} 条，请分批提交", 400)

    objs: list[CourseResource] = []
    for item in items:
        objs.append(
            CourseResource(
                course_id=course_id,
                created_by=user.id,
                title=item.title.strip(),
                kind=_normalize_kind(item.kind),
                url=_normalize_url(item.url),
                description=(item.description or "").strip() or None,
            )
        )
    db.add_all(objs)
    db.commit()
    for obj in objs:
        db.refresh(obj)
    return [_to_out(obj, course.name, user.real_name) for obj in objs]


def _get_resource(db: Session, resource_id: int) -> CourseResource:
    obj = db.get(CourseResource, resource_id)
    if obj is None:
        raise AppError("NOT_FOUND", "资料不存在", 404)
    return obj


def update_resource(db: Session, user: User, resource_id: int, payload) -> dict:
    obj = _get_resource(db, resource_id)
    course = _course(db, obj.course_id)
    _assert_can_write(db, user, course)
    if payload.title is not None:
        obj.title = payload.title.strip()
    if payload.kind is not None:
        obj.kind = _normalize_kind(payload.kind)
    if payload.url is not None:
        obj.url = _normalize_url(payload.url)
    if payload.description is not None:
        obj.description = payload.description.strip() or None
    db.commit()
    db.refresh(obj)
    return _to_out(obj, course.name, _author_name(db, obj.created_by))


def delete_resource(db: Session, user: User, resource_id: int) -> None:
    obj = _get_resource(db, resource_id)
    course = _course(db, obj.course_id)
    _assert_can_write(db, user, course)
    db.delete(obj)
    db.commit()


def get_download_resource(db: Session, user: User, resource_id: int) -> CourseResource:
    """中转下载前校验可见性：学生须已选课、教师须本人课程、管理员只读。"""
    obj = _get_resource(db, resource_id)
    course = _course(db, obj.course_id)
    _assert_can_read(db, user, course, obj.course_id)
    return obj