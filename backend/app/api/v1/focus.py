"""专注萌宠路由：开始、心跳、离开上报、结算、状态、宠物。

仅学生可用；计时与结算口径全部在服务端完成。
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import User
from app.schemas.ai_focus import (
    FocusFinishResult,
    FocusStartRequest,
    FocusStartResult,
    FocusStatus,
    HeartbeatResult,
    LeaveRequest,
    LeaveResult,
    PetAccessoryRequest,
    PetOutfitRequest,
    PetSpeciesRequest,
    PetState,
)
from app.services import focus_service

router = APIRouter(prefix="/focus", tags=["专注萌宠"])


@router.post("/sessions", response_model=FocusStartResult, status_code=201, summary="开始专注（服务端计时）")
def start(
    payload: FocusStartRequest,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    """planned_minutes 10-120；已有进行中的会话返回 409 FOCUS_RUNNING。"""
    return focus_service.start(db, user, payload.planned_minutes)


@router.post("/sessions/{session_id}/heartbeat", response_model=HeartbeatResult, summary="心跳（取服务端时间）")
def heartbeat(
    session_id: int,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    return focus_service.heartbeat(db, user, session_id)


@router.post("/sessions/{session_id}/leave", response_model=LeaveResult, summary="上报离开（前端 blur/隐藏页时调用）")
def leave(
    session_id: int,
    payload: LeaveRequest,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    """前端只上报离开事件与秒数，服务端按单次上限截断后累加。"""
    return focus_service.leave(db, user, session_id, payload.away_seconds)


@router.post("/sessions/{session_id}/finish", response_model=FocusFinishResult, summary="结束并结算")
def finish(
    session_id: int,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    """幂等：已结算的会话再次调用只回放结果（counted=false, reason=ALREADY_FINISHED）。"""
    return focus_service.finish(db, user, session_id)


@router.get("/status", response_model=FocusStatus, summary="今日专注汇总 + 宠物 + 进行中会话")
def get_status(
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    return focus_service.status(db, user)


@router.get("/pet", response_model=PetState, summary="我的萌宠状态")
def get_pet(
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    return focus_service.my_pet(db, user)


@router.post("/pet/species", response_model=PetState, summary="选择萌宠种类（小狗/小猫/绵羊）")
def choose_species(
    payload: PetSpeciesRequest,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    """species 只接受 dog / cat / sheep，其它返回 400 INVALID_SPECIES。"""
    return focus_service.set_species(db, user, payload.species)


@router.post("/pet/outfit", response_model=PetState, summary="穿/脱萌宠衣服（按累计成长值解锁）")
def choose_outfit(
    payload: PetOutfitRequest,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    """成长值未达门槛返回 409 OUTFIT_LOCKED；outfit_id=none 表示脱下。"""
    return focus_service.wear_outfit(db, user, payload.outfit_id)


@router.post("/pet/accessory", response_model=PetState, summary="戴/摘萌宠配饰（帽子/围巾/耳机/眼镜）")
def choose_accessory(
    payload: PetAccessoryRequest,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    """slot ∈ hat/neck/ear/eye，四个槽位可同时穿戴；item=none 摘下；未解锁 409 ACCESSORY_LOCKED。"""
    return focus_service.wear_accessory(db, user, payload.slot, payload.item)