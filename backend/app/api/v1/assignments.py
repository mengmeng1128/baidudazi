"""作业与提交路由。

路径显式书写（不加 router 前缀），因为 `GET /submissions/my` 与 `/assignments/**` 属于同一业务组。
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.entities import User
from app.schemas.teaching import (
    AIFeedbackResult,
    AssignmentCreate,
    AssignmentOut,
    AssignmentUpdate,
    ReviewRequest,
    ReviewResult,
    SubmissionOut,
    SubmitRequest,
    SubmitResult,
)
from app.services import assignment_service

router = APIRouter(tags=["作业"])


@router.get("/assignments", response_model=list[AssignmentOut], summary="作业列表（按角色过滤）")
def list_assignments(
    course_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """学生：已选课程下的作业 + 我的提交/分数；教师：本人课程（可带 course_id）；管理员：全部。"""
    return assignment_service.list_assignments(db, user, course_id)


@router.post("/assignments", response_model=AssignmentOut, summary="教师发布作业")
def create_assignment(
    payload: AssignmentCreate,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    """deadline 格式 `YYYY-MM-DD HH:MM:SS`；只能给自己任课的课程发布。"""
    return assignment_service.create_assignment(db, user, payload)


@router.patch("/assignments/{assignment_id}", response_model=AssignmentOut, summary="修改作业")
def update_assignment(
    assignment_id: int,
    payload: AssignmentUpdate,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    return assignment_service.update_assignment(db, user, assignment_id, payload)


@router.get("/assignments/{assignment_id}", response_model=AssignmentOut, summary="作业详情")
def get_assignment(
    assignment_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """学生必须已选该课程（否则 403 NOT_ENROLLED）；教师需为任课教师。"""
    return assignment_service.get_assignment_detail(db, user, assignment_id)


@router.post("/assignments/{assignment_id}/submissions", response_model=SubmitResult,
             summary="学生提交作业（截止前可覆盖）")
def submit(
    assignment_id: int,
    payload: SubmitRequest,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    """截止后仍可提交，返回 is_late=true；重复提交为覆盖更新，状态回到 submitted。"""
    return assignment_service.submit(db, user, assignment_id, payload.content_text, payload.image_urls)


@router.get("/assignments/{assignment_id}/submissions", response_model=list[SubmissionOut],
            summary="教师查看某作业的全部提交")
def list_submissions(
    assignment_id: int,
    user: User = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
) -> list[dict]:
    return assignment_service.list_submissions(db, user, assignment_id)


@router.post("/submissions/{submission_id}/review", response_model=ReviewResult, summary="批阅：分数 + 评语")
def review(
    submission_id: int,
    payload: ReviewRequest,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    """score 0-100（越界由 pydantic 返回 422）；可同时提交教师改写后的 AI 反馈。"""
    return assignment_service.review_submission(db, user, submission_id, payload)


@router.post("/submissions/{submission_id}/ai-feedback", response_model=AIFeedbackResult,
             summary="生成 AI 鼓励性反馈（无 Key 走模板）")
def ai_feedback(
    submission_id: int,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    """返回 degraded=true 表示未调用模型（未配置 Key / 超时 / 报错），内容来自模板兜底。"""
    return assignment_service.generate_ai_feedback(db, user, submission_id)