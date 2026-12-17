"""课前预习业务逻辑（批次1-4）。

规则：
- 教师只能给自己的课程发布/修改预习（复用 course_service.assert_owner）；
- 学生只能看自己已选课程的预习，未选课返回 403 NOT_ENROLLED；
- 标记已读幂等：重复调用返回首次阅读时间，不新增记录；
- 教师端返回 read_count / class_size，用于课堂前看完成情况。
"""
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.course import Course, Enrollment
from app.models.entities import User
from app.models.prestudy import Prestudy, PrestudyRead
from app.repositories import course_repo, user_repo
from app.services import course_service

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
ACTIVE_ENROLLMENT = "selected"


def _fmt(value: datetime | None) -> str:
    return value.strftime(TIME_FORMAT) if value else ""


def _parse_time(text: str) -> datetime:
    try:
        return datetime.strptime(text.strip(), TIME_FORMAT)
    except (ValueError, AttributeError):
        raise AppError("INVALID_DEADLINE", "时间格式应为 YYYY-MM-DD HH:MM:SS", 400) from None


def _student_id(db: Session, user: User) -> int:
    sid = user_repo.get_student_profile_id(db, user.id)
    if sid is None:
        raise AppError("FORBIDDEN", "当前账号没有学生档案", 403)
    return sid


def _enrolled(db: Session, student_id: int, course_id: int) -> bool:
    row = db.execute(
        select(Enrollment.id).where(
            Enrollment.student_id == student_id,
            Enrollment.course_id == course_id,
            Enrollment.status == ACTIVE_ENROLLMENT,
        )
    ).first()
    return row is not None


def _class_size(db: Session, course_id: int) -> int:
    return db.execute(
        select(func.count())
        .select_from(Enrollment)
        .where(Enrollment.course_id == course_id, Enrollment.status == ACTIVE_ENROLLMENT)
    ).scalar_one()


def _course(db: Session, course_id: int) -> Course:
    course = course_repo.get_course(db, course_id)
    if course is None:
        raise AppError("NOT_FOUND", "课程不存在", 404)
    return course


def _prestudy(db: Session, prestudy_id: int) -> Prestudy:
    obj = db.get(Prestudy, prestudy_id)
    if obj is None:
        raise AppError("NOT_FOUND", "预习任务不存在", 404)
    return obj


def _read_map(db: Session, prestudy_ids: list[int], student_id: int) -> dict[int, datetime]:
    if not prestudy_ids:
        return {}
    rows = db.execute(
        select(PrestudyRead.prestudy_id, PrestudyRead.read_at).where(
            PrestudyRead.student_id == student_id,
            PrestudyRead.prestudy_id.in_(prestudy_ids),
        )
    ).all()
    return {pid: at for pid, at in rows}


def _read_counts(db: Session, prestudy_ids: list[int]) -> dict[int, int]:
    if not prestudy_ids:
        return {}
    rows = db.execute(
        select(PrestudyRead.prestudy_id, func.count())
        .where(PrestudyRead.prestudy_id.in_(prestudy_ids))
        .group_by(PrestudyRead.prestudy_id)
    ).all()
    return {pid: count for pid, count in rows}


def _to_out(obj: Prestudy, course_name: str, **extra) -> dict:
    data = {
        "id": obj.id,
        "course_id": obj.course_id,
        "course_name": course_name,
        "title": obj.title,
        "content": obj.content,
        "resource_url": obj.resource_url or "",
        "deadline": _fmt(obj.deadline),
        "created_at": _fmt(obj.created_at),
    }
    data.update(extra)
    return data


def _course_prestudies(db: Session, course_id: int) -> list[Prestudy]:
    return list(
        db.execute(
            select(Prestudy)
            .where(Prestudy.course_id == course_id)
            .order_by(Prestudy.created_at.desc(), Prestudy.id.desc())
        )
        .scalars()
        .all()
    )


# ---------- 查询 ----------
def list_for_course(db: Session, user: User, course_id: int) -> list[dict]:
    course = _course(db, course_id)
    items = _course_prestudies(db, course_id)
    ids = [i.id for i in items]

    if user.role == "student":
        sid = _student_id(db, user)
        if not _enrolled(db, sid, course_id):
            raise AppError("NOT_ENROLLED", "还没选这门课，看不到预习任务", 403)
        reads = _read_map(db, ids, sid)
        return [
            _to_out(i, course.name, is_read=i.id in reads, read_at=_fmt(reads.get(i.id)))
            for i in items
        ]

    # 教师：只能看自己的课；管理员放行
    course_service.assert_owner(db, user, course)
    counts = _read_counts(db, ids)
    size = _class_size(db, course_id)
    return [_to_out(i, course.name, read_count=counts.get(i.id, 0), class_size=size) for i in items]


def list_my(db: Session, user: User) -> list[dict]:
    """学生：所有已选课程的预习任务，按创建时间倒序，最多 50 条。"""
    sid = _student_id(db, user)
    course_ids = [
        row[0]
        for row in db.execute(
            select(Enrollment.course_id).where(
                Enrollment.student_id == sid, Enrollment.status == ACTIVE_ENROLLMENT
            )
        ).all()
    ]
    if not course_ids:
        return []
    rows = db.execute(
        select(Prestudy, Course.name)
        .join(Course, Course.id == Prestudy.course_id)
        .where(Prestudy.course_id.in_(course_ids))
        .order_by(Prestudy.created_at.desc(), Prestudy.id.desc())
        .limit(50)
    ).all()
    reads = _read_map(db, [obj.id for obj, _ in rows], sid)
    return [
        _to_out(obj, course_name, is_read=obj.id in reads, read_at=_fmt(reads.get(obj.id)))
        for obj, course_name in rows
    ]


# ---------- 写入 ----------
def create(db: Session, user: User, course_id: int, payload) -> dict:
    course = _course(db, course_id)
    course_service.assert_owner(db, user, course)
    obj = Prestudy(
        course_id=course_id,
        created_by=user.id,
        title=payload.title.strip(),
        content=payload.content.strip(),
        resource_url=(payload.resource_url or "").strip() or None,
        deadline=_parse_time(payload.deadline) if payload.deadline else None,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return _to_out(obj, course.name, read_count=0, class_size=_class_size(db, course_id))


def update(db: Session, user: User, prestudy_id: int, payload) -> dict:
    obj = _prestudy(db, prestudy_id)
    course = _course(db, obj.course_id)
    course_service.assert_owner(db, user, course)
    if payload.title is not None:
        obj.title = payload.title.strip()
    if payload.content is not None:
        obj.content = payload.content.strip()
    if payload.resource_url is not None:
        obj.resource_url = payload.resource_url.strip() or None
    if payload.deadline is not None:
        obj.deadline = _parse_time(payload.deadline) if payload.deadline.strip() else None
    db.commit()
    db.refresh(obj)
    counts = _read_counts(db, [obj.id])
    return _to_out(obj, course.name, read_count=counts.get(obj.id, 0), class_size=_class_size(db, obj.course_id))


def mark_read(db: Session, user: User, prestudy_id: int) -> dict:
    obj = _prestudy(db, prestudy_id)
    sid = _student_id(db, user)
    if not _enrolled(db, sid, obj.course_id):
        raise AppError("NOT_ENROLLED", "还没选这门课，不能标记预习", 403)
    existing = db.execute(
        select(PrestudyRead).where(
            PrestudyRead.prestudy_id == prestudy_id, PrestudyRead.student_id == sid
        )
    ).scalar_one_or_none()
    if existing is None:
        existing = PrestudyRead(prestudy_id=prestudy_id, student_id=sid)
        db.add(existing)
        db.commit()
        db.refresh(existing)
    return {"prestudy_id": prestudy_id, "is_read": True, "read_at": _fmt(existing.read_at)}