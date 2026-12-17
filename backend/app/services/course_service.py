"""课程 / 审核 / 选课业务逻辑。

规则集中在这里，路由只做参数校验与响应组装：
- 课程状态机：draft → pending → approved / rejected（rejected 可改后重新 pending）→ archived
- 选课三重校验：课程状态必须 approved / 不能重复选 / 已选人数不超容量（行锁 + 事务内计数防超卖）
- 教师归属校验：非管理员只能操作自己任课的课程
"""
from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.course import Course, CourseAudit, Enrollment
from app.models.entities import User
from app.repositories import course_repo, user_repo
from app.schemas.course import CourseCreate, CourseUpdate

STATUS_DRAFT = "draft"
STATUS_PENDING = "pending"
STATUS_APPROVED = "approved"
STATUS_REJECTED = "rejected"
STATUS_ARCHIVED = "archived"

ENROLL_SELECTED = "selected"
ENROLL_DROPPED = "dropped"


# ---------- 公共 ----------
def _fmt_time(value: datetime | None) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S") if value else ""


def _teacher_id(db: Session, user: User) -> int:
    tid = user_repo.get_teacher_profile_id(db, user.id)
    if tid is None:
        raise AppError("FORBIDDEN", "当前账号没有教师档案", 403)
    return tid


def _student_id(db: Session, user: User) -> int:
    sid = user_repo.get_student_profile_id(db, user.id)
    if sid is None:
        raise AppError("FORBIDDEN", "当前账号没有学生档案", 403)
    return sid


def assert_owner(db: Session, user: User, course: Course) -> None:
    """资源级隔离：管理员放行，教师只能动自己任课的课程。"""
    if user.role == "admin":
        return
    if user.role != "teacher":
        raise AppError("ROLE_DENIED", "该操作不属于你的角色权限", 403)
    if course.teacher_id != _teacher_id(db, user):
        raise AppError("FORBIDDEN", "只能操作自己任课的课程", 403)


def to_course_out(row, *, is_enrolled: bool = False, can_enroll: bool = False) -> dict:
    """把 (Course, dept_name, teacher_name, enrolled) 行转成响应字典。"""
    course, dept_name, teacher_name, enrolled = row
    enrolled = int(enrolled or 0)
    return {
        "id": course.id,
        "code": course.code,
        "name": course.name,
        "dept_id": course.dept_id,
        "dept_name": dept_name,
        "teacher_id": course.teacher_id,
        "teacher_name": teacher_name,
        "semester": course.semester,
        "credit": float(course.credit),
        "hours": course.hours,
        "capacity": course.capacity,
        "enrolled": enrolled,
        "remain": max(0, course.capacity - enrolled),
        "status": course.status,
        "reject_reason": course.reject_reason,
        "description": course.description,
        "schedule_text": course.schedule_text,
        "is_enrolled": is_enrolled,
        "can_enroll": can_enroll,
    }


# ---------- 课程查询 ----------
def list_courses(
    db: Session,
    user: User,
    *,
    semester: str | None = None,
    keyword: str | None = None,
    status: str | None = None,
    mine: bool = False,
) -> list[dict]:
    if user.role == "student":
        sid = _student_id(db, user)
        my_course_ids = {row[0].course_id for row in course_repo.list_my_enrollments(db, sid, semester)}
        rows = course_repo.list_course_rows(db, semester=semester, keyword=keyword, status=STATUS_APPROVED)
        return [
            to_course_out(
                row,
                is_enrolled=row[0].id in my_course_ids,
                can_enroll=row[0].id not in my_course_ids and int(row[3] or 0) < row[0].capacity,
            )
            for row in rows
        ]

    if user.role == "teacher":
        tid = _teacher_id(db, user)
        if mine:
            rows = course_repo.list_course_rows(db, semester=semester, keyword=keyword, status=status, teacher_id=tid)
        else:
            rows = course_repo.list_course_rows(db, semester=semester, keyword=keyword, status=STATUS_APPROVED)
        return [to_course_out(row) for row in rows]

    # 管理员：全量，可按状态筛选
    rows = course_repo.list_course_rows(db, semester=semester, keyword=keyword, status=status)
    return [to_course_out(row) for row in rows]


def get_course_detail(db: Session, user: User, course_id: int) -> dict:
    row = course_repo.get_course_row(db, course_id)
    if row is None:
        raise AppError("NOT_FOUND", "课程不存在", 404)
    course = row[0]

    if user.role == "student":
        # 学生只能看到已通过审核的课程；未通过的按"不存在"处理，避免泄露
        if course.status != STATUS_APPROVED:
            raise AppError("NOT_FOUND", "课程不存在或尚未开放选课", 404)
        sid = _student_id(db, user)
        enrolled = course_repo.get_enrollment(db, course_id, sid)
        is_enrolled = bool(enrolled and enrolled.status == ENROLL_SELECTED)
        has_room = int(row[3] or 0) < course.capacity
        return to_course_out(row, is_enrolled=is_enrolled, can_enroll=(not is_enrolled) and has_room)

    if user.role == "teacher":
        assert_owner(db, user, course)
    return to_course_out(row)


def get_course_students(db: Session, user: User, course_id: int) -> list[dict]:
    course = course_repo.get_course(db, course_id)
    if course is None:
        raise AppError("NOT_FOUND", "课程不存在", 404)
    assert_owner(db, user, course)

    return [
        {
            "student_id": student.id,
            "student_no": student.student_no,
            "name": name,
            "class_name": student.class_name,
            "major_name": major_name,
            "enrolled_at": _fmt_time(selected_at),
        }
        for student, name, major_name, selected_at in course_repo.list_course_students(db, course_id)
    ]


# ---------- 课程维护 ----------
def create_course(db: Session, user: User, payload: CourseCreate) -> dict:
    tid = _teacher_id(db, user)
    if course_repo.find_by_code_semester(db, payload.code, payload.semester):
        raise AppError(
            "COURSE_CODE_EXISTS",
            f"课程号 {payload.code} 在 {payload.semester} 学期已存在",
            409,
        )

    course = Course(
        code=payload.code,
        name=payload.name,
        dept_id=payload.dept_id,
        teacher_id=tid,
        semester=payload.semester,
        credit=payload.credit,
        hours=payload.hours,
        capacity=payload.capacity,
        description=payload.description,
        schedule_text=payload.schedule_text,
        status=STATUS_PENDING if payload.submit else STATUS_DRAFT,
    )
    course_repo.add_course(db, course)
    db.commit()
    return to_course_out(course_repo.get_course_row(db, course.id))


def update_course(db: Session, user: User, course_id: int, payload: CourseUpdate) -> dict:
    course = course_repo.get_course(db, course_id)
    if course is None:
        raise AppError("NOT_FOUND", "课程不存在", 404)
    assert_owner(db, user, course)

    data = payload.model_dump(exclude_unset=True)
    new_status = data.pop("status", None)

    if user.role == "teacher" and course.status not in (STATUS_DRAFT, STATUS_REJECTED):
        raise AppError("COURSE_LOCKED", "该课程已提交审核或已通过，不能再修改", 409)

    for field, value in data.items():
        setattr(course, field, value)

    if new_status is not None:
        if user.role != "teacher":
            raise AppError("INVALID_STATUS_TRANSITION", "管理员请通过审核接口改变课程状态", 400)
        if course.status not in (STATUS_DRAFT, STATUS_REJECTED):
            raise AppError("INVALID_STATUS_TRANSITION", f"当前状态 {course.status} 不允许重新提交审核", 409)
        course.status = STATUS_PENDING
        course.reject_reason = None

    db.commit()
    return to_course_out(course_repo.get_course_row(db, course_id))


def archive_course(db: Session, course_id: int) -> None:
    course = course_repo.get_course(db, course_id)
    if course is None:
        raise AppError("NOT_FOUND", "课程不存在", 404)
    if course.status == STATUS_ARCHIVED:
        return
    course.status = STATUS_ARCHIVED
    db.commit()


# ---------- 审核 ----------
def list_pending_audits(db: Session) -> list[dict]:
    rows = course_repo.list_course_rows(db, status=STATUS_PENDING)
    return [
        {
            "course_id": row[0].id,
            "code": row[0].code,
            "name": row[0].name,
            "teacher_name": row[2],
            "credit": float(row[0].credit),
            "capacity": row[0].capacity,
            "enrolled": int(row[3] or 0),
            "semester": row[0].semester,
            "created_at": _fmt_time(row[0].created_at),
        }
        for row in rows
    ]


def audit_course(db: Session, auditor: User, course_id: int, action: str, remark: str | None) -> dict:
    course = course_repo.get_course(db, course_id)
    if course is None:
        raise AppError("NOT_FOUND", "课程不存在", 404)
    if course.status != STATUS_PENDING:
        raise AppError("INVALID_STATUS", f"该课程当前状态为 {course.status}，不在待审核列表", 409)

    remark = (remark or "").strip() or None
    if action == "reject" and not remark:
        raise AppError("REMARK_REQUIRED", "驳回必须填写意见，便于教师修改", 400)

    course.status = STATUS_APPROVED if action == "approve" else STATUS_REJECTED
    course.reject_reason = None if action == "approve" else remark
    course_repo.add_audit(
        db,
        CourseAudit(course_id=course.id, auditor_id=auditor.id, action=action, remark=remark),
    )
    db.commit()
    return to_course_out(course_repo.get_course_row(db, course_id))


# ---------- 选课 ----------
def list_my_enrollments(db: Session, user: User, semester: str | None = None) -> list[dict]:
    sid = _student_id(db, user)
    return [
        {
            "enrollment_id": enrollment.id,
            "course_id": course.id,
            "code": course.code,
            "name": course.name,
            "credit": float(course.credit),
            "teacher_name": teacher_name,
            "semester": course.semester,
            "schedule_text": course.schedule_text,
            "status": enrollment.status,
            "selected_at": _fmt_time(enrollment.selected_at),
        }
        for enrollment, course, teacher_name in course_repo.list_my_enrollments(db, sid, semester)
    ]


def enroll(db: Session, user: User, course_id: int) -> dict:
    sid = _student_id(db, user)

    try:
        # 行锁：同一门课的并发选课在此排队，配合事务内 count 防止超选
        course = course_repo.get_course(db, course_id, for_update=True)
        if course is None:
            raise AppError("NOT_FOUND", "课程不存在", 404)
        if course.status != STATUS_APPROVED:
            raise AppError("COURSE_NOT_OPEN", f"课程当前状态为 {course.status}，暂不可选", 409)

        existing = course_repo.get_enrollment(db, course_id, sid)
        if existing is not None and existing.status == ENROLL_SELECTED:
            raise AppError("ALREADY_ENROLLED", "你已选过这门课", 409)

        enrolled = course_repo.count_selected(db, course_id)
        if enrolled >= course.capacity:
            raise AppError("COURSE_FULL", f"课程已满（{enrolled}/{course.capacity}），请选择其他课程", 409)

        if existing is not None:
            existing.status = ENROLL_SELECTED
            existing.selected_at = datetime.now()
            existing.dropped_at = None
            enrollment = existing
        else:
            enrollment = Enrollment(
                course_id=course_id, student_id=sid, status=ENROLL_SELECTED, selected_at=datetime.now()
            )
            db.add(enrollment)

        db.commit()
        db.refresh(enrollment)
    except IntegrityError:
        # 唯一键兜底：并发重复提交时由数据库拒绝
        db.rollback()
        raise AppError("ALREADY_ENROLLED", "你已选过这门课", 409) from None

    row = course_repo.get_course_row(db, course_id)
    remaining = max(0, course.capacity - (enrolled + 1))
    return {
        "enrollment_id": enrollment.id,
        "course": to_course_out(row, is_enrolled=True),
        "remaining": remaining,
    }


def drop_enrollment(db: Session, user: User, enrollment_id: int) -> None:
    sid = _student_id(db, user)
    enrollment = course_repo.get_enrollment_by_id(db, enrollment_id)
    if enrollment is None or enrollment.student_id != sid:
        raise AppError("NOT_FOUND", "选课记录不存在", 404)
    if enrollment.status != ENROLL_SELECTED:
        raise AppError("NOT_ENROLLED", "该课程当前不在已选状态", 409)

    enrollment.status = ENROLL_DROPPED
    enrollment.dropped_at = datetime.now()
    db.commit()