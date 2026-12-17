"""课程视频业务逻辑（批次2-3）。

规则：
- 教师只能给自己课程登记视频（复用 assert_owner）；学生限已选课成员；
- url 必须是本站 /uploads/ 下的 mp4/webm，且大小 ≤ 50MB，避免登记外链或超大文件；
- 只登记元信息，不搬运文件；删除文件由运维处理（演示不做）。
"""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.course import Course, Enrollment
from app.models.entities import User
from app.models.video import CourseVideo
from app.repositories import course_repo, user_repo
from app.services import course_service

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
ACTIVE_ENROLLMENT = "selected"
MAX_VIDEO_BYTES = 50 * 1024 * 1024
VIDEO_SUFFIXES = (".mp4", ".webm")
MAX_LIST = 50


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


def _to_out(obj: CourseVideo, course_name: str, author_name: str) -> dict:
    return {
        "id": obj.id,
        "course_id": obj.course_id,
        "course_name": course_name,
        "title": obj.title,
        "url": obj.url,
        "size_bytes": obj.size_bytes,
        "size_mb": round(obj.size_bytes / (1024 * 1024), 2),
        "content_type": obj.content_type,
        "created_at": _fmt(obj.created_at),
        "author_name": author_name,
    }


def create_video(db: Session, user: User, course_id: int, payload) -> dict:
    course = _course(db, course_id)
    course_service.assert_owner(db, user, course)
    url = payload.url.strip()
    if not url.startswith("/uploads/") or not url.lower().endswith(VIDEO_SUFFIXES):
        raise AppError("INVALID_VIDEO_URL", "视频地址必须是 /uploads/ 下的 mp4 或 webm 文件", 400)
    if payload.size_bytes > MAX_VIDEO_BYTES:
        raise AppError("VIDEO_TOO_LARGE", "视频不能超过 50MB", 413)
    obj = CourseVideo(
        course_id=course_id,
        created_by=user.id,
        title=payload.title.strip(),
        url=url,
        size_bytes=payload.size_bytes,
        content_type=payload.content_type.strip() or "video/mp4",
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return _to_out(obj, course.name, user.real_name)


def list_videos(db: Session, user: User, course_id: int) -> list[dict]:
    course = _course(db, course_id)
    if user.role == "student":
        sid = _student_id(db, user)
        if not _enrolled(db, sid, course_id):
            raise AppError("NOT_ENROLLED", "还没选这门课，看不了课程视频", 403)
    else:
        course_service.assert_owner(db, user, course)

    rows = db.execute(
        select(CourseVideo, User.real_name)
        .select_from(CourseVideo)
        .join(User, User.id == CourseVideo.created_by)
        .where(CourseVideo.course_id == course_id)
        .order_by(CourseVideo.created_at.desc(), CourseVideo.id.desc())
        .limit(MAX_LIST)
    ).all()
    return [_to_out(obj, course.name, name) for obj, name in rows]