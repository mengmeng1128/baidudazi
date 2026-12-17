"""班级分组与作业分发路由（批次3-3）。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import User
from app.schemas.class_group import (
    ClassCreate,
    ClassOut,
    DistributeRequest,
    DistributeResult,
)
from app.services import class_group_service

router = APIRouter(tags=["班级分组"])


@router.post("/courses/{course_id}/classes", response_model=ClassOut, status_code=201, summary="创建班级分组（教师）")
def create_class(
    course_id: int,
    payload: ClassCreate,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> ClassOut:
    return ClassOut(**class_group_service.create_class(
        db, user, course_id, payload.name.strip(), payload.note, payload.student_ids
    ))


@router.get("/courses/{course_id}/classes", response_model=list[ClassOut], summary="课程分组列表（教师）")
def list_classes(
    course_id: int,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> list[ClassOut]:
    return [ClassOut(**x) for x in class_group_service.list_classes(db, user, course_id)]


@router.post(
    "/assignments/{assignment_id}/distribute",
    response_model=DistributeResult,
    summary="分发作业到班级（教师；空数组=撤销）",
)
def distribute(
    assignment_id: int,
    payload: DistributeRequest,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> DistributeResult:
    return DistributeResult(**class_group_service.distribute(db, user, assignment_id, payload.class_ids))


@router.get("/assignments/{assignment_id}/targets", response_model=DistributeResult, summary="作业分发目标")
def targets(
    assignment_id: int,
    user: User = Depends(require_roles("teacher", "student")),
    db: Session = Depends(get_db),
) -> DistributeResult:
    return DistributeResult(**class_group_service.targets_of(db, user, assignment_id))