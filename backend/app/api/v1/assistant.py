"""AI 数字人助教路由：提问、会话列表、会话消息。

三角色均可用；scene 由后端按角色写入。作业类问题走"只给思路"分支。
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.entities import User
from app.schemas.ai_focus import AskRequest, AskResult, SessionDetail, SessionItem
from app.services import assistant_service

router = APIRouter(tags=["AI 助教"])


@router.post("/assistant/messages", response_model=AskResult, summary="向助教提问（三角色可用）")
def ask(
    payload: AskRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """作业类问题只给思路与步骤；无 Key / 超时 / 检索为空时 degraded=true，HTTP 仍 200。"""
    return assistant_service.ask(db, user, payload.question, payload.session_id)


@router.get("/assistant/sessions", response_model=list[SessionItem], summary="我的会话列表")
def list_sessions(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    return assistant_service.list_sessions(db, user)


@router.get("/assistant/sessions/{session_id}", response_model=SessionDetail, summary="会话消息记录")
def get_session(
    session_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """只能读自己的会话，他人会话返回 404（不暴露存在性）。"""
    return assistant_service.get_session_detail(db, user, session_id)