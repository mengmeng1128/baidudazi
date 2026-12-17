"""管理员审核路由（批次3-4）：身份审核 + 评论审核。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import User
from app.schemas.admin_review import (
    CommentOut,
    HideCommentRequest,
    HideCommentResult,
    IdentityOut,
    ReviewIdentityRequest,
)
from app.services import admin_review_service

router = APIRouter(tags=["管理员审核"])


@router.get("/admin/identities", response_model=list[IdentityOut], summary="身份申请列表（管理员）")
def list_identities(
    status: str | None = None,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> list[IdentityOut]:
    return [IdentityOut(**x) for x in admin_review_service.list_identities(db, user, status)]


@router.post("/admin/identities/{request_id}/review", response_model=IdentityOut, summary="审核身份（驳回必填理由）")
def review_identity(
    request_id: int,
    payload: ReviewIdentityRequest,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> IdentityOut:
    return IdentityOut(**admin_review_service.review_identity(db, user, request_id, payload.approve, payload.reason))


@router.get("/admin/comments", response_model=list[CommentOut], summary="评论列表（提问 + 讨论，管理员）")
def list_comments(
    type: str | None = None,
    keyword: str | None = None,
    hidden: bool | None = None,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> list[CommentOut]:
    return [CommentOut(**x) for x in admin_review_service.list_comments(db, user, type, keyword, hidden)]


@router.post("/admin/comments/hide", response_model=HideCommentResult, summary="隐藏 / 恢复评论（管理员）")
def hide_comment(
    payload: HideCommentRequest,
    user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> HideCommentResult:
    return HideCommentResult(**admin_review_service.hide_comment(db, user, payload.type, payload.id, payload.hidden))