"""作业业务逻辑：发布、提交（迟交判定 + 覆盖更新）、批阅、AI 鼓励反馈。

规则：
- 学生只能给自己已选课程交作业；未选课 → 403 NOT_ENROLLED；
- 截止后再交不拒绝，只标 is_late=true（痛点"先交再改"体验）；
- 重复提交是覆盖更新，状态回到 submitted（已批阅的需重新批阅）；
- 教师只能操作自己任课课程的作业与批阅（复用 course_service.assert_owner）。
"""
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.models.entities import User
from app.models.teaching import Assignment, Submission, SubmissionReview
from app.repositories import course_repo, teaching_repo, user_repo
from app.schemas.teaching import AssignmentCreate, AssignmentUpdate, ReviewRequest
from app.services import course_service, feedback_service

DEADLINE_FORMAT = "%Y-%m-%d %H:%M:%S"
STATUS_SUBMITTED = "submitted"
STATUS_REVIEWED = "reviewed"


def _fmt(value: datetime | None) -> str:
    return value.strftime(DEADLINE_FORMAT) if value else ""


def _parse_deadline(text: str) -> datetime:
    try:
        return datetime.strptime(text.strip(), DEADLINE_FORMAT)
    except (ValueError, AttributeError):
        raise AppError("INVALID_DEADLINE", "截止时间格式应为 YYYY-MM-DD HH:MM:SS", 400) from None


def _student_id(db: Session, user: User) -> int:
    sid = user_repo.get_student_profile_id(db, user.id)
    if sid is None:
        raise AppError("FORBIDDEN", "当前账号没有学生档案", 403)
    return sid


def _teacher_id(db: Session, user: User) -> int:
    tid = user_repo.get_teacher_profile_id(db, user.id)
    if tid is None:
        raise AppError("FORBIDDEN", "当前账号没有教师档案", 403)
    return tid


def _own_course_ids(db: Session, user: User) -> set[int]:
    tid = _teacher_id(db, user)
    return {row[0].id for row in course_repo.list_course_rows(db, teacher_id=tid)}


def _assignment_course(db: Session, assignment: Assignment):
    course = course_repo.get_course(db, assignment.course_id)
    if course is None:
        raise AppError("NOT_FOUND", "作业所属课程不存在", 404)
    return course


# ---------- 查询 ----------
def list_assignments(db: Session, user: User, course_id: int | None = None) -> list[dict]:
    if user.role == "student":
        sid = _student_id(db, user)
        items = []
        for row in teaching_repo.list_assignments_for_student(db, sid, course_id):
            assignment, course_name, sub_id, is_late, status, submitted_at, score, tc, ac = row
            items.append({
                "id": assignment.id,
                "course_id": assignment.course_id,
                "course_name": course_name,
                "title": assignment.title,
                "content": assignment.content,
                "deadline": _fmt(assignment.deadline),
                "created_at": _fmt(assignment.created_at),
                "submitted": sub_id is not None,
                "is_late": bool(is_late) if sub_id is not None else False,
                "status": status,
                "score": float(score) if score is not None else None,
                "teacher_comment": tc,
                "ai_comment": ac,
            })
        return items

    if user.role == "teacher":
        allowed = _own_course_ids(db, user)
        if course_id is not None:
            course = course_repo.get_course(db, course_id)
            if course is None:
                raise AppError("NOT_FOUND", "课程不存在", 404)
            course_service.assert_owner(db, user, course)
            allowed = {course_id}
    else:
        allowed = None  # 管理员：全部

    items = []
    for row in teaching_repo.list_assignments_for_teacher(db, course_id):
        assignment, course_name, submitted_count, pending_count = row
        if allowed is not None and assignment.course_id not in allowed:
            continue
        items.append({
            "id": assignment.id,
            "course_id": assignment.course_id,
            "course_name": course_name,
            "title": assignment.title,
            "content": assignment.content,
            "deadline": _fmt(assignment.deadline),
            "created_at": _fmt(assignment.created_at),
            "submitted_count": int(submitted_count or 0),
            "pending_count": int(pending_count or 0),
        })
    return items


def get_assignment_detail(db: Session, user: User, assignment_id: int) -> dict:
    assignment = teaching_repo.get_assignment(db, assignment_id)
    if assignment is None:
        raise AppError("NOT_FOUND", "作业不存在", 404)
    course = _assignment_course(db, assignment)

    if user.role == "student":
        sid = _student_id(db, user)
        if not teaching_repo.is_enrolled(db, assignment.course_id, sid):
            raise AppError("NOT_ENROLLED", "你没有选这门课", 403)
        submission = teaching_repo.get_submission(db, assignment_id, sid)
        review = teaching_repo.get_review(db, submission.id) if submission else None
        return {
            "id": assignment.id,
            "course_id": assignment.course_id,
            "course_name": course.name,
            "title": assignment.title,
            "content": assignment.content,
            "deadline": _fmt(assignment.deadline),
            "created_at": _fmt(assignment.created_at),
            "submitted": submission is not None,
            "is_late": bool(submission.is_late) if submission else False,
            "status": submission.status if submission else None,
            "score": float(review.score) if review and review.score is not None else None,
            "teacher_comment": review.teacher_comment if review else None,
            "ai_comment": review.ai_comment if review else None,
            "images": teaching_repo.list_image_urls(db, submission.id) if submission else [],
        }

    course_service.assert_owner(db, user, course)
    submitted_count = len(teaching_repo.list_submissions(db, assignment_id))
    return {
        "id": assignment.id,
        "course_id": assignment.course_id,
        "course_name": course.name,
        "title": assignment.title,
        "content": assignment.content,
        "deadline": _fmt(assignment.deadline),
        "created_at": _fmt(assignment.created_at),
        "submitted_count": submitted_count,
    }


# ---------- 教师维护 ----------
def create_assignment(db: Session, user: User, payload: AssignmentCreate) -> dict:
    course = course_repo.get_course(db, payload.course_id)
    if course is None:
        raise AppError("NOT_FOUND", "课程不存在", 404)
    course_service.assert_owner(db, user, course)

    assignment = Assignment(
        course_id=course.id,
        title=payload.title.strip(),
        content=payload.content,
        deadline=_parse_deadline(payload.deadline),
        created_by=user.id,
    )
    teaching_repo.add_assignment(db, assignment)
    db.commit()
    return get_assignment_detail(db, user, assignment.id)


def update_assignment(db: Session, user: User, assignment_id: int, payload: AssignmentUpdate) -> dict:
    assignment = teaching_repo.get_assignment(db, assignment_id)
    if assignment is None:
        raise AppError("NOT_FOUND", "作业不存在", 404)
    course = _assignment_course(db, assignment)
    course_service.assert_owner(db, user, course)

    data = payload.model_dump(exclude_unset=True)
    if "deadline" in data and data["deadline"]:
        assignment.deadline = _parse_deadline(data["deadline"])
    if data.get("title"):
        assignment.title = data["title"].strip()
    if data.get("content"):
        assignment.content = data["content"]
    db.commit()
    return get_assignment_detail(db, user, assignment_id)


# ---------- 学生提交 ----------
def submit(db: Session, user: User, assignment_id: int, content_text: str,
           image_urls: list[str] | None = None) -> dict:
    """提交作业：文本必填，配图可选（最多 6 张，须来自本站 /uploads）。

    配图地址做前缀校验，防止把任意外链塞进数据库；重提交整体替换配图。
    """
    images = [u.strip() for u in (image_urls or []) if u and u.strip()]
    images = list(dict.fromkeys(images))
    if len(images) > 6:
        raise AppError("TOO_MANY_IMAGES", "一次最多 6 张配图", 400)
    for url in images:
        if not url.startswith("/uploads/"):
            raise AppError("INVALID_IMAGE_URL", "配图地址必须来自本站上传接口", 400)

    sid = _student_id(db, user)
    assignment = teaching_repo.get_assignment(db, assignment_id)
    if assignment is None:
        raise AppError("NOT_FOUND", "作业不存在", 404)
    if not teaching_repo.is_enrolled(db, assignment.course_id, sid):
        raise AppError("NOT_ENROLLED", "你没有选这门课，不能提交该作业", 403)

    now = datetime.now()
    is_late = now > assignment.deadline
    submission = teaching_repo.get_submission(db, assignment_id, sid)
    if submission is None:
        submission = Submission(
            assignment_id=assignment_id, student_id=sid, content_text=content_text,
            is_late=is_late, status=STATUS_SUBMITTED, submitted_at=now,
        )
        db.add(submission)
    else:
        submission.content_text = content_text
        submission.is_late = is_late
        submission.status = STATUS_SUBMITTED
        submission.submitted_at = now

    db.flush()
    teaching_repo.replace_images(db, submission.id, images)
    db.commit()
    db.refresh(submission)
    return {
        "submission_id": submission.id,
        "images": images,
        "is_late": bool(submission.is_late),
        "status": submission.status,
        "submitted_at": _fmt(submission.submitted_at),
    }


def list_submissions(db: Session, user: User, assignment_id: int) -> list[dict]:
    assignment = teaching_repo.get_assignment(db, assignment_id)
    if assignment is None:
        raise AppError("NOT_FOUND", "作业不存在", 404)
    course = _assignment_course(db, assignment)
    course_service.assert_owner(db, user, course)

    return [
        {
            "submission_id": row[0].id,
            "student_id": row[0].student_id,
            "student_no": row[1],
            "name": row[2],
            "class_name": row[3],
            "content_text": row[0].content_text,
            "submitted_at": _fmt(row[0].submitted_at),
            "is_late": bool(row[0].is_late),
            "status": row[0].status,
            "score": float(row[4]) if row[4] is not None else None,
            "teacher_comment": row[5],
            "ai_comment": row[6],
            "ai_status": row[7] or "none",
            "images": teaching_repo.list_image_urls(db, row[0].id),
        }
        for row in teaching_repo.list_submissions(db, assignment_id)
    ]


# ---------- 批阅 ----------
def review_submission(db: Session, user: User, submission_id: int, payload: ReviewRequest) -> dict:
    submission = teaching_repo.get_submission_by_id(db, submission_id)
    if submission is None:
        raise AppError("NOT_FOUND", "提交记录不存在", 404)
    assignment = teaching_repo.get_assignment(db, submission.assignment_id)
    course = _assignment_course(db, assignment)
    course_service.assert_owner(db, user, course)

    review = teaching_repo.get_review(db, submission_id)
    if review is None:
        review = SubmissionReview(submission_id=submission_id, reviewer_id=user.id, ai_status="none")
        db.add(review)

    review.score = payload.score
    review.teacher_comment = payload.teacher_comment
    if payload.ai_comment is not None:
        review.ai_comment = payload.ai_comment
        review.ai_status = "done"
    submission.status = STATUS_REVIEWED
    db.commit()

    return {
        "submission_id": submission_id,
        "status": submission.status,
        "score": float(payload.score),
        "teacher_comment": payload.teacher_comment,
        "ai_comment": review.ai_comment,
    }


def generate_ai_feedback(db: Session, user: User, submission_id: int) -> dict:
    """生成鼓励性反馈草稿并落库；无 Key/超时走模板，返回 degraded=True。"""
    submission = teaching_repo.get_submission_by_id(db, submission_id)
    if submission is None:
        raise AppError("NOT_FOUND", "提交记录不存在", 404)
    assignment = teaching_repo.get_assignment(db, submission.assignment_id)
    course = _assignment_course(db, assignment)
    course_service.assert_owner(db, user, course)

    review = teaching_repo.get_review(db, submission_id)
    score = float(review.score) if review and review.score is not None else None
    teacher_comment = review.teacher_comment if review else None

    text, degraded = feedback_service.generate_feedback(
        db, user.id,
        score=score,
        is_late=bool(submission.is_late),
        content=submission.content_text,
        teacher_comment=teacher_comment,
        assignment_title=assignment.title,
    )

    if review is None:
        review = SubmissionReview(submission_id=submission_id, reviewer_id=user.id, ai_status="none")
        db.add(review)
    review.ai_comment = text
    review.ai_status = "failed" if degraded else "done"
    db.commit()

    return {
        "ai_comment": text,
        "degraded": degraded,
        "source": "template" if degraded else "deepseek",
    }


def ai_status_hint() -> str:
    """给前端展示当前 AI 模式（配置了 Key 才有真正生成）。"""
    return "deepseek" if settings.ai_enabled else "template"