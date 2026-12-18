"""在线画图业务逻辑（批次2-2）。

规则：
- 学生只能给自己已选课交作品；教师按课程查看全部作品并写评语（复用 assert_owner）；
- 作品以笔画 JSON 保存，后端只校验格式与体积（不以图片形式落盘，免去存储依赖）；
- 教师评语可覆盖重写，重复评图以最后一次为准。
"""
import json
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import DRAWING_UNSUPPORTED_COURSE_KEYWORDS
from app.core.errors import AppError
from app.models.course import Course, Enrollment
from app.models.drawing import Drawing
from app.models.entities import Student, User
from app.repositories import course_repo, user_repo
from app.services import course_service

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
ACTIVE_ENROLLMENT = "selected"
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


def _validate_strokes(raw: str) -> None:
    """必须是笔画数组：非空、元素有 p 坐标列表。"""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        raise AppError("INVALID_STROKES", "笔画数据不是合法 JSON", 400) from None
    if not isinstance(data, list) or not data:
        raise AppError("INVALID_STROKES", "至少画一笔再保存", 400)
    for stroke in data:
        if not isinstance(stroke, dict) or not isinstance(stroke.get("p"), list) or not stroke["p"]:
            raise AppError("INVALID_STROKES", "笔画数据缺少坐标点", 400)


def _to_out(obj: Drawing, course_name: str, student_no: str, student_name: str) -> dict:
    return {
        "id": obj.id,
        "course_id": obj.course_id,
        "course_name": course_name,
        "student_id": obj.student_id,
        "student_no": student_no,
        "student_name": student_name,
        "title": obj.title,
        "strokes": obj.strokes,
        "review": obj.review or "",
        "reviewed_at": _fmt(obj.reviewed_at),
        "created_at": _fmt(obj.created_at),
        "is_reviewed": bool(obj.review),
    }


def _student_info(db: Session, student_id: int):
    return db.execute(
        select(Student.student_no, User.real_name)
        .select_from(Student)
        .join(User, User.id == Student.user_id)
        .where(Student.id == student_id)
    ).first()


def assert_drawing_course(course: Course) -> None:
    """英语等语言类课程不开放画图：课程名命中关键词即拒绝，前端下拉也会过滤掉。"""
    if any(k in course.name for k in DRAWING_UNSUPPORTED_COURSE_KEYWORDS):
        raise AppError(
            "DRAWING_COURSE_UNSUPPORTED",
            f"「{course.name}」不开放在线画图，请选择专业类课程",
            400,
        )


def save_drawing(db: Session, user: User, course_id: int, payload) -> dict:
    course = _course(db, course_id)
    assert_drawing_course(course)
    sid = _student_id(db, user)
    if not _enrolled(db, sid, course_id):
        raise AppError("NOT_ENROLLED", "还没选这门课，不能提交画作", 403)
    _validate_strokes(payload.strokes)
    obj = Drawing(
        course_id=course_id,
        student_id=sid,
        title=payload.title.strip(),
        strokes=payload.strokes,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    row = _student_info(db, sid)
    return _to_out(obj, course.name, row[0] if row else "", row[1] if row else "")


def list_drawings(db: Session, user: User, course_id: int) -> list[dict]:
    course = _course(db, course_id)
    rows = db.execute(
        select(Drawing, Student.student_no, User.real_name)
        .select_from(Drawing)
        .join(Student, Student.id == Drawing.student_id)
        .join(User, User.id == Student.user_id)
        .where(Drawing.course_id == course_id)
        .order_by(Drawing.created_at.desc(), Drawing.id.desc())
        .limit(MAX_LIST)
    ).all()

    if user.role == "student":
        sid = _student_id(db, user)
        if not _enrolled(db, sid, course_id):
            raise AppError("NOT_ENROLLED", "还没选这门课，看不到画作", 403)
        rows = [r for r in rows if r[0].student_id == sid]
    else:
        course_service.assert_owner(db, user, course)

    return [_to_out(obj, course.name, no, name) for obj, no, name in rows]


def review_drawing(db: Session, user: User, drawing_id: int, payload) -> dict:
    obj = db.get(Drawing, drawing_id)
    if obj is None:
        raise AppError("NOT_FOUND", "画作不存在", 404)
    course = _course(db, obj.course_id)
    course_service.assert_owner(db, user, course)
    obj.review = payload.review.strip()
    obj.reviewed_by = user.id
    obj.reviewed_at = datetime.now()
    db.commit()
    db.refresh(obj)
    row = _student_info(db, obj.student_id)
    return _to_out(obj, course.name, row[0] if row else "", row[1] if row else "")