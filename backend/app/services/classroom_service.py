"""班级空间业务逻辑（批次2-1）：签到 / 点名 / 提问 / 讨论。

规则：
- 空间以课程为单位，成员 = enrollment.status='selected' 的学生；
- 教师只能操作自己任课课程（复用 course_service.assert_owner）；学生限已选课成员；
- 签到码 4 位随机数字，限时有效；重复签到幂等（返回首次签到时间）；
- 点名结果只接受 present / absent / late，点名对象必须在该课名单内；
- 提问由学生发起、教师回答；讨论学生与教师都能发，学生可见全班内容。
"""
import secrets
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.classroom import (
    ClassCheckin,
    ClassCheckinRecord,
    ClassDiscussion,
    ClassQuestion,
    ClassRollcall,
)
from app.models.course import Course, Enrollment
from app.models.entities import Student, User
from app.repositories import course_repo, user_repo
from app.services import course_service

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
ACTIVE_ENROLLMENT = "selected"
ROLLCALL_RESULTS = {"present", "absent", "late"}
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


def _class_size(db: Session, course_id: int) -> int:
    return db.execute(
        select(func.count())
        .select_from(Enrollment)
        .where(Enrollment.course_id == course_id, Enrollment.status == ACTIVE_ENROLLMENT)
    ).scalar_one()


def _members(db: Session, course_id: int) -> list:
    return db.execute(
        select(Student.id, Student.student_no, User.real_name, Student.class_name)
        .select_from(Student)
        .join(User, User.id == Student.user_id)
        .join(Enrollment, Enrollment.student_id == Student.id)
        .where(Enrollment.course_id == course_id, Enrollment.status == ACTIVE_ENROLLMENT)
        .order_by(Student.student_no)
    ).all()


def _assert_member(db: Session, user: User, course_id: int) -> int | None:
    """学生必须是成员并返回 student_id；教师/管理员校验课程归属，返回 None。"""
    if user.role == "student":
        sid = _student_id(db, user)
        if not _enrolled(db, sid, course_id):
            raise AppError("NOT_ENROLLED", "还没选这门课，进不了这个班级空间", 403)
        return sid
    course_service.assert_owner(db, user, _course(db, course_id))
    return None


# ---------- 签到 ----------
def _checkin_out(db: Session, obj: ClassCheckin, course_name: str, *, with_records: bool, student_id: int | None) -> dict:
    checked = db.execute(
        select(func.count())
        .select_from(ClassCheckinRecord)
        .where(ClassCheckinRecord.checkin_id == obj.id)
    ).scalar_one()
    my_checked = False
    if student_id is not None:
        my_checked = (
            db.execute(
                select(ClassCheckinRecord.id).where(
                    ClassCheckinRecord.checkin_id == obj.id,
                    ClassCheckinRecord.student_id == student_id,
                )
            ).first()
            is not None
        )
    records = []
    if with_records:
        rows = db.execute(
            select(Student.student_no, User.real_name, ClassCheckinRecord.checked_at)
            .select_from(ClassCheckinRecord)
            .join(Student, Student.id == ClassCheckinRecord.student_id)
            .join(User, User.id == Student.user_id)
            .where(ClassCheckinRecord.checkin_id == obj.id)
            .order_by(ClassCheckinRecord.checked_at)
        ).all()
        records = [
            {"student_no": no, "student_id": 0, "name": name, "checked_at": _fmt(at)}
            for no, name, at in rows
        ]
    return {
        "id": obj.id,
        "course_id": obj.course_id,
        "course_name": course_name,
        "title": obj.title,
        "code": obj.code,
        "opened_at": _fmt(obj.opened_at),
        "closes_at": _fmt(obj.closes_at),
        "is_open": datetime.now() <= obj.closes_at,
        "total": _class_size(db, obj.course_id),
        "checked": checked,
        "my_checked": my_checked,
        "records": records,
    }


def create_checkin(db: Session, user: User, course_id: int, payload) -> dict:
    course = _course(db, course_id)
    course_service.assert_owner(db, user, course)
    now = datetime.now()
    code = str(secrets.randbelow(9000) + 1000)
    obj = ClassCheckin(
        course_id=course_id,
        title=payload.title.strip(),
        code=code,
        created_by=user.id,
        opened_at=now,
        closes_at=now + timedelta(minutes=payload.minutes),
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return _checkin_out(db, obj, course.name, with_records=True, student_id=None)


def list_checkins(db: Session, user: User, course_id: int) -> list[dict]:
    course = _course(db, course_id)
    sid = _assert_member(db, user, course_id)
    items = list(
        db.execute(
            select(ClassCheckin)
            .where(ClassCheckin.course_id == course_id)
            .order_by(ClassCheckin.created_at.desc(), ClassCheckin.id.desc())
            .limit(MAX_LIST)
        )
        .scalars()
        .all()
    )
    # 学生视角必须带 student_id，否则 my_checked 恒为 false（学生签完仍看到输入框）
    return [_checkin_out(db, obj, course.name, with_records=False, student_id=sid) for obj in items]


def checkin_detail(db: Session, user: User, checkin_id: int) -> dict:
    obj = db.get(ClassCheckin, checkin_id)
    if obj is None:
        raise AppError("NOT_FOUND", "签到不存在", 404)
    course = _course(db, obj.course_id)
    sid = _assert_member(db, user, obj.course_id)
    return _checkin_out(db, obj, course.name, with_records=user.role != "student", student_id=sid)


def do_checkin(db: Session, user: User, checkin_id: int, code: str) -> dict:
    obj = db.get(ClassCheckin, checkin_id)
    if obj is None:
        raise AppError("NOT_FOUND", "签到不存在", 404)
    sid = _student_id(db, user)
    if not _enrolled(db, sid, obj.course_id):
        raise AppError("NOT_ENROLLED", "还没选这门课，不能签到", 403)
    if datetime.now() > obj.closes_at:
        raise AppError("CHECKIN_CLOSED", "这次签到已经结束了", 409)
    if code.strip() != obj.code:
        raise AppError("WRONG_CODE", "签到码不对，再听一下老师报的 4 位数", 400)

    existing = db.execute(
        select(ClassCheckinRecord).where(
            ClassCheckinRecord.checkin_id == obj.id, ClassCheckinRecord.student_id == sid
        )
    ).scalar_one_or_none()
    if existing is None:
        existing = ClassCheckinRecord(checkin_id=obj.id, student_id=sid)
        db.add(existing)
        db.commit()
        db.refresh(existing)
    count = db.execute(
        select(func.count())
        .select_from(ClassCheckinRecord)
        .where(ClassCheckinRecord.checkin_id == obj.id)
    ).scalar_one()
    return {
        "checkin_id": obj.id,
        "checked": True,
        "checked_at": _fmt(existing.checked_at),
        "checked_count": count,
    }


# ---------- 点名 ----------
def random_rollcall(db: Session, user: User, course_id: int) -> dict:
    course = _course(db, course_id)
    course_service.assert_owner(db, user, course)
    rows = _members(db, course_id)
    if not rows:
        raise AppError("NO_STUDENTS", "这门课还没有学生", 400)
    sid, no, name, class_name = rows[secrets.randbelow(len(rows))]
    return {"student_id": sid, "student_no": no, "name": name, "class_name": class_name}


def record_rollcall(db: Session, user: User, course_id: int, payload) -> dict:
    course = _course(db, course_id)
    course_service.assert_owner(db, user, course)
    if payload.result not in ROLLCALL_RESULTS:
        raise AppError("INVALID_RESULT", "点名结果只能是 present / absent / late", 400)
    if not _enrolled(db, payload.student_id, course_id):
        raise AppError("NOT_IN_COURSE", "该学生不在这门课名单里", 400)
    row = db.execute(
        select(Student.student_no, User.real_name)
        .select_from(Student)
        .join(User, User.id == Student.user_id)
        .where(Student.id == payload.student_id)
    ).first()
    obj = ClassRollcall(
        course_id=course_id,
        student_id=payload.student_id,
        result=payload.result,
        created_by=user.id,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return {
        "id": obj.id,
        "course_id": course_id,
        "student_id": obj.student_id,
        "student_no": row[0] if row else "",
        "name": row[1] if row else "",
        "result": obj.result,
        "created_at": _fmt(obj.created_at),
    }


def list_rollcalls(db: Session, user: User, course_id: int) -> list[dict]:
    course = _course(db, course_id)
    course_service.assert_owner(db, user, course)
    rows = db.execute(
        select(ClassRollcall, Student.student_no, User.real_name)
        .select_from(ClassRollcall)
        .join(Student, Student.id == ClassRollcall.student_id)
        .join(User, User.id == Student.user_id)
        .where(ClassRollcall.course_id == course_id)
        .order_by(ClassRollcall.created_at.desc(), ClassRollcall.id.desc())
        .limit(MAX_LIST)
    ).all()
    return [
        {
            "id": obj.id,
            "course_id": obj.course_id,
            "student_id": obj.student_id,
            "student_no": no,
            "name": name,
            "result": obj.result,
            "created_at": _fmt(obj.created_at),
        }
        for obj, no, name in rows
    ]


# ---------- 提问 ----------
def _question_out(obj: ClassQuestion, student_no: str, name: str) -> dict:
    return {
        "id": obj.id,
        "course_id": obj.course_id,
        "student_id": obj.student_id,
        "student_no": student_no,
        "student_name": name,
        "content": obj.content,
        "status": obj.status,
        "answer": obj.answer or "",
        "answered_at": _fmt(obj.answered_at),
        "created_at": _fmt(obj.created_at),
    }


def create_question(db: Session, user: User, course_id: int, payload) -> dict:
    _assert_member(db, user, course_id)
    sid = _student_id(db, user)
    obj = ClassQuestion(course_id=course_id, student_id=sid, content=payload.content.strip(), status="open")
    db.add(obj)
    db.commit()
    db.refresh(obj)
    row = db.execute(
        select(Student.student_no, User.real_name)
        .select_from(Student)
        .join(User, User.id == Student.user_id)
        .where(Student.id == sid)
    ).first()
    return _question_out(obj, row[0], row[1])


def list_questions(db: Session, user: User, course_id: int) -> list[dict]:
    _assert_member(db, user, course_id)
    rows = db.execute(
        select(ClassQuestion, Student.student_no, User.real_name)
        .select_from(ClassQuestion)
        .join(Student, Student.id == ClassQuestion.student_id)
        .join(User, User.id == Student.user_id)
        .where(ClassQuestion.course_id == course_id, ClassQuestion.is_hidden.is_(False))
        .order_by(ClassQuestion.created_at.desc(), ClassQuestion.id.desc())
        .limit(MAX_LIST)
    ).all()
    return [_question_out(obj, no, name) for obj, no, name in rows]


def answer_question(db: Session, user: User, question_id: int, payload) -> dict:
    obj = db.get(ClassQuestion, question_id)
    if obj is None:
        raise AppError("NOT_FOUND", "提问不存在", 404)
    course = _course(db, obj.course_id)
    course_service.assert_owner(db, user, course)
    obj.answer = payload.answer.strip()
    obj.answered_by = user.id
    obj.answered_at = datetime.now()
    obj.status = "answered"
    db.commit()
    db.refresh(obj)
    row = db.execute(
        select(Student.student_no, User.real_name)
        .select_from(Student)
        .join(User, User.id == Student.user_id)
        .where(Student.id == obj.student_id)
    ).first()
    return _question_out(obj, row[0] if row else "", row[1] if row else "")


# ---------- 讨论 ----------
def _discussion_out(obj: ClassDiscussion, name: str, role: str) -> dict:
    return {
        "id": obj.id,
        "course_id": obj.course_id,
        "user_id": obj.user_id,
        "author_name": name,
        "role": role,
        "content": obj.content,
        "created_at": _fmt(obj.created_at),
    }


def create_discussion(db: Session, user: User, course_id: int, payload) -> dict:
    _assert_member(db, user, course_id)
    obj = ClassDiscussion(course_id=course_id, user_id=user.id, content=payload.content.strip())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return _discussion_out(obj, user.real_name, user.role)


def list_discussions(db: Session, user: User, course_id: int) -> list[dict]:
    _assert_member(db, user, course_id)
    rows = db.execute(
        select(ClassDiscussion, User.real_name, User.role)
        .select_from(ClassDiscussion)
        .join(User, User.id == ClassDiscussion.user_id)
        .where(ClassDiscussion.course_id == course_id, ClassDiscussion.is_hidden.is_(False))
        .order_by(ClassDiscussion.created_at.desc(), ClassDiscussion.id.desc())
        .limit(MAX_LIST)
    ).all()
    return [_discussion_out(obj, name, role) for obj, name, role in rows]