"""AI 情绪树洞路由（批次3-1）：学生埋心事 / 教师介入 / 管理员审核。"""
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import User
from app.schemas.mood import (
    AdminReviewRequest,
    ResolveRequest,
    TeacherReplyRequest,
    WhisperCreate,
    WhisperOut,
)
from app.services import mood_service

router = APIRouter(tags=["AI 情绪树洞"])


@router.post(
    "/mood/whispers",
    response_model=WhisperOut,
    status_code=status.HTTP_201_CREATED,
    summary="把心事埋到树上（学生）",
)
def create_whisper(
    payload: WhisperCreate,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    """落库为 pending，AI 先回一句（无 Key 时模板 + ai_degraded=true）；管理员审核通过后教师可见。"""
    return mood_service.create_whisper(db, user, payload)


@router.patch(
    "/mood/whispers/{whisper_id}/resolve",
    response_model=WhisperOut,
    summary="放下心事：树上那颗球升空变成星星（学生，可改色）",
)
def resolve_whisper(
    whisper_id: int,
    payload: ResolveRequest,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    """幂等：重复调用只更新颜色/位置；位置留空时按 id 稳定分配。"""
    return mood_service.resolve_whisper(db, user, whisper_id, payload)


@router.get("/mood/whispers/my", response_model=list[WhisperOut], summary="我的心事（学生）")
def my_whispers(
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> list[dict]:
    return mood_service.list_my(db, user)


@router.get(
    "/courses/{course_id}/mood/whispers",
    response_model=list[WhisperOut],
    summary="班级树洞（教师，只看审核通过且匿名）",
)
def course_whispers(
    course_id: int,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> list[dict]:
    return mood_service.list_for_course(db, user, course_id)


@router.post(
    "/mood/whispers/{whisper_id}/teacher-reply",
    response_model=WhisperOut,
    summary="教师介入回复（自愿）",
)
def teacher_reply(
    whisper_id: int,
    payload: TeacherReplyRequest,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    """只对审核通过的心事生效；未通过 409 WHISPER_NOT_APPROVED。"""
    return mood_service.teacher_reply(db, user, whisper_id, payload)


@router.get(
    "/admin/mood/whispers",
    response_model=list[WhisperOut],
    summary="树洞审核列表（管理员）",
)
def admin_whispers(
    status_filter: str | None = Query(default=None, alias="status", description="pending / approved / rejected"),
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> list[dict]:
    return mood_service.admin_list(db, user, status_filter)


@router.post(
    "/admin/mood/whispers/{whisper_id}/review",
    response_model=WhisperOut,
    summary="树洞审核（管理员：通过 / 驳回）",
)
def admin_review(
    whisper_id: int,
    payload: AdminReviewRequest,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    """rejected 必须带理由；理由为空 400 REASON_REQUIRED。"""
    return mood_service.admin_review(db, user, whisper_id, payload)