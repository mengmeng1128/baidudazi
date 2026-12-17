"""作业 / 成绩数据访问。只做查询与写入，业务规则在 service。"""
from datetime import datetime

from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.orm import Session

from app.models.class_group import AssignmentTarget, CourseClassMember
from app.models.course import Course, Enrollment
from app.models.entities import Major, Student, Teacher, User
from app.models.teaching import Assignment, Grade, Submission, SubmissionImage, SubmissionReview

SELECTED = "selected"


# ---------- 作业 ----------
def list_assignments_for_student(db: Session, student_id: int, course_id: int | None = None):
    """学生已选课程下的作业 + 我的提交与批阅结果。"""
    stmt = (
        select(
            Assignment,
            Course.name.label("course_name"),
            Submission.id.label("submission_id"),
            Submission.is_late,
            Submission.status,
            Submission.submitted_at,
            SubmissionReview.score,
            SubmissionReview.teacher_comment,
            SubmissionReview.ai_comment,
        )
        .join(Course, Assignment.course_id == Course.id)
        .join(
            Enrollment,
            and_(Enrollment.course_id == Course.id, Enrollment.student_id == student_id,
                 Enrollment.status == SELECTED),
        )
        .outerjoin(
            Submission,
            and_(Submission.assignment_id == Assignment.id, Submission.student_id == student_id),
        )
        .outerjoin(SubmissionReview, SubmissionReview.submission_id == Submission.id)
    )
    # 分发过滤（批次3-3）：作业只要有 target 记录，就仅对目标班级成员可见；无 target = 全课可见
    targeted = select(AssignmentTarget.id).where(AssignmentTarget.assignment_id == Assignment.id).exists()
    mine = (
        select(AssignmentTarget.assignment_id)
        .join(CourseClassMember, CourseClassMember.class_id == AssignmentTarget.class_id)
        .where(CourseClassMember.student_id == student_id)
    )
    stmt = stmt.where(or_(~targeted, Assignment.id.in_(mine)))
    if course_id:
        stmt = stmt.where(Assignment.course_id == course_id)
    return db.execute(stmt.order_by(Assignment.deadline.asc())).all()


def list_assignments_for_teacher(db: Session, course_id: int | None = None):
    """教师（或管理员）视角：作业 + 提交数 / 待批数。"""
    submitted = (
        select(func.count(Submission.id)).where(Submission.assignment_id == Assignment.id).correlate(Assignment)
        .scalar_subquery()
    )
    pending = (
        select(func.count(Submission.id))
        .where(and_(Submission.assignment_id == Assignment.id, Submission.status == "submitted"))
        .correlate(Assignment).scalar_subquery()
    )
    stmt = (
        select(Assignment, Course.name.label("course_name"), submitted.label("submitted_count"),
               pending.label("pending_count"))
        .join(Course, Assignment.course_id == Course.id)
    )
    if course_id:
        stmt = stmt.where(Assignment.course_id == course_id)
    return db.execute(stmt.order_by(Assignment.deadline.asc())).all()


def get_assignment(db: Session, assignment_id: int) -> Assignment | None:
    return db.get(Assignment, assignment_id)


def add_assignment(db: Session, assignment: Assignment) -> Assignment:
    db.add(assignment)
    db.flush()
    return assignment


def get_submission(db: Session, assignment_id: int, student_id: int) -> Submission | None:
    return db.scalar(
        select(Submission).where(Submission.assignment_id == assignment_id, Submission.student_id == student_id)
    )


def get_submission_by_id(db: Session, submission_id: int) -> Submission | None:
    return db.get(Submission, submission_id)


def list_image_urls(db: Session, submission_id: int) -> list[str]:
    """取某次提交的配图地址（按 seq 排序）。"""
    rows = db.execute(
        select(SubmissionImage.url)
        .where(SubmissionImage.submission_id == submission_id)
        .order_by(SubmissionImage.seq, SubmissionImage.id)
    ).all()
    return [row[0] for row in rows]


def replace_images(db: Session, submission_id: int, urls: list[str]) -> None:
    """重提交时整体替换配图（旧的删掉，不累积）。"""
    db.execute(delete(SubmissionImage).where(SubmissionImage.submission_id == submission_id))
    for idx, url in enumerate(urls):
        db.add(SubmissionImage(submission_id=submission_id, url=url, seq=idx))
    db.flush()


def list_submissions(db: Session, assignment_id: int):
    return db.execute(
        select(
            Submission,
            Student.student_no,
            User.real_name.label("name"),
            Student.class_name,
            SubmissionReview.score,
            SubmissionReview.teacher_comment,
            SubmissionReview.ai_comment,
            SubmissionReview.ai_status,
        )
        .join(Student, Submission.student_id == Student.id)
        .join(User, Student.user_id == User.id)
        .outerjoin(SubmissionReview, SubmissionReview.submission_id == Submission.id)
        .where(Submission.assignment_id == assignment_id)
        .order_by(Student.student_no)
    ).all()


def get_review(db: Session, submission_id: int) -> SubmissionReview | None:
    return db.scalar(select(SubmissionReview).where(SubmissionReview.submission_id == submission_id))


def is_enrolled(db: Session, course_id: int, student_id: int) -> bool:
    return db.scalar(
        select(Enrollment.id).where(
            Enrollment.course_id == course_id, Enrollment.student_id == student_id, Enrollment.status == SELECTED
        ).limit(1)
    ) is not None


# ---------- 成绩 ----------
def list_my_grades(db: Session, student_id: int):
    return db.execute(
        select(Grade, Course.code, Course.name, Course.credit, User.real_name.label("teacher_name"))
        .join(Course, Grade.course_id == Course.id)
        .join(Teacher, Course.teacher_id == Teacher.id)
        .join(User, Teacher.user_id == User.id)
        .where(Grade.student_id == student_id)
        .order_by(Course.id)
    ).all()


def list_course_grades(db: Session, course_id: int):
    """课程下已选学生（含未录成绩者，便于教师一次录完）。"""
    return db.execute(
        select(
            Student.id.label("student_id"),
            Student.student_no,
            User.real_name.label("name"),
            Student.class_name,
            Grade.usual_score,
            Grade.exam_score,
            Grade.final_score,
        )
        .join(Enrollment, and_(Enrollment.student_id == Student.id, Enrollment.course_id == course_id,
                               Enrollment.status == SELECTED))
        .join(User, Student.user_id == User.id)
        .outerjoin(Grade, and_(Grade.student_id == Student.id, Grade.course_id == course_id))
        .order_by(Student.student_no)
    ).all()


def get_grade(db: Session, course_id: int, student_id: int) -> Grade | None:
    return db.scalar(select(Grade).where(Grade.course_id == course_id, Grade.student_id == student_id))


def add_grade(db: Session, grade: Grade) -> None:
    db.add(grade)


def alerts_by_student(db: Session, student_id: int, threshold: float):
    return db.execute(
        select(Grade, Course.name, Course.id.label("cid"))
        .join(Course, Grade.course_id == Course.id)
        .where(Grade.student_id == student_id, Grade.final_score.is_not(None), Grade.final_score < threshold)
        .order_by(Grade.final_score)
    ).all()


def alerts_by_course(db: Session, course_id: int, threshold: float):
    return db.execute(
        select(Grade, Course.name, Student.id.label("sid"), Student.student_no, User.real_name.label("name"))
        .join(Course, Grade.course_id == Course.id)
        .join(Student, Grade.student_id == Student.id)
        .join(User, Student.user_id == User.id)
        .where(Grade.course_id == course_id, Grade.final_score.is_not(None), Grade.final_score < threshold)
        .order_by(Grade.final_score)
    ).all()


def alerts_all(db: Session, teacher_id: int | None, threshold: float):
    stmt = (
        select(Grade, Course.name, Student.id.label("sid"), Student.student_no, User.real_name.label("name"),
               Course.teacher_id)
        .join(Course, Grade.course_id == Course.id)
        .join(Student, Grade.student_id == Student.id)
        .join(User, Student.user_id == User.id)
        .where(Grade.final_score.is_not(None), Grade.final_score < threshold)
    )
    if teacher_id is not None:
        stmt = stmt.where(Course.teacher_id == teacher_id)
    return db.execute(stmt.order_by(Grade.final_score)).all()


def now() -> datetime:
    return datetime.now()