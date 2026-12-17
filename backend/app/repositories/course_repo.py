"""课程数据访问：只做查询与写入，业务判断在 service。"""
from sqlalchemy import Select, and_, func, select
from sqlalchemy.orm import Session

from app.models.course import Course, CourseAudit, Enrollment
from app.models.entities import Dept, Major, Student, Teacher, User

STATUS_SELECTED = "selected"


def _enrolled_count_subquery():
    """相关子查询：统计某课程的 selected 人数，避免额外查询与脏读冗余字段。"""
    return (
        select(func.count(Enrollment.id))
        .where(and_(Enrollment.course_id == Course.id, Enrollment.status == STATUS_SELECTED))
        .correlate(Course)
        .scalar_subquery()
    )


def base_query() -> Select:
    """课程 + 院系名 + 教师名 + 已选人数。"""
    return (
        select(
            Course,
            Dept.name.label("dept_name"),
            User.real_name.label("teacher_name"),
            _enrolled_count_subquery().label("enrolled"),
        )
        .join(Dept, Course.dept_id == Dept.id)
        .join(Teacher, Course.teacher_id == Teacher.id)
        .join(User, Teacher.user_id == User.id)
    )


def get_course_row(db: Session, course_id: int):
    return db.execute(base_query().where(Course.id == course_id)).first()


def get_course(db: Session, course_id: int, for_update: bool = False) -> Course | None:
    stmt = select(Course).where(Course.id == course_id)
    if for_update:
        stmt = stmt.with_for_update()
    return db.scalar(stmt)


def list_course_rows(
    db: Session,
    *,
    semester: str | None = None,
    keyword: str | None = None,
    status: str | None = None,
    status_in: list[str] | None = None,
    teacher_id: int | None = None,
):
    stmt = base_query()
    if semester:
        stmt = stmt.where(Course.semester == semester)
    if keyword:
        like = f"%{keyword.strip()}%"
        stmt = stmt.where((Course.name.like(like)) | (Course.code.like(like)))
    if status:
        stmt = stmt.where(Course.status == status)
    if status_in:
        stmt = stmt.where(Course.status.in_(status_in))
    if teacher_id is not None:
        stmt = stmt.where(Course.teacher_id == teacher_id)
    return db.execute(stmt.order_by(Course.created_at.desc(), Course.id.desc())).all()


def find_by_code_semester(db: Session, code: str, semester: str) -> Course | None:
    return db.scalar(select(Course).where(Course.code == code, Course.semester == semester))


def add_course(db: Session, course: Course) -> Course:
    db.add(course)
    db.flush()
    return course


def add_audit(db: Session, audit: CourseAudit) -> None:
    db.add(audit)


def get_enrollment(db: Session, course_id: int, student_id: int) -> Enrollment | None:
    return db.scalar(
        select(Enrollment).where(Enrollment.course_id == course_id, Enrollment.student_id == student_id)
    )


def get_enrollment_by_id(db: Session, enrollment_id: int) -> Enrollment | None:
    return db.get(Enrollment, enrollment_id)


def count_selected(db: Session, course_id: int) -> int:
    return (
        db.scalar(
            select(func.count(Enrollment.id)).where(
                Enrollment.course_id == course_id, Enrollment.status == STATUS_SELECTED
            )
        )
        or 0
    )


def list_my_enrollments(db: Session, student_id: int, semester: str | None = None):
    stmt = (
        select(Enrollment, Course, User.real_name.label("teacher_name"))
        .join(Course, Enrollment.course_id == Course.id)
        .join(Teacher, Course.teacher_id == Teacher.id)
        .join(User, Teacher.user_id == User.id)
        .where(Enrollment.student_id == student_id, Enrollment.status == STATUS_SELECTED)
    )
    if semester:
        stmt = stmt.where(Course.semester == semester)
    return db.execute(stmt.order_by(Course.id)).all()


def list_course_students(db: Session, course_id: int):
    return db.execute(
        select(Student, User.real_name.label("name"), Major.name.label("major_name"), Enrollment.selected_at)
        .join(Enrollment, and_(Enrollment.student_id == Student.id, Enrollment.course_id == course_id))
        .join(User, Student.user_id == User.id)
        .join(Major, Student.major_id == Major.id)
        .where(Enrollment.status == STATUS_SELECTED)
        .order_by(Student.student_no)
    ).all()