"""教务管理端接口（D1 下午：课程审核）。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import User
from app.schemas.course import AuditOut, AuditRequest, CourseOut
from app.services import course_service

router = APIRouter(prefix="/admin", tags=["教务管理"])


@router.get("/course-audits", response_model=list[AuditOut], summary="待审核课程列表")
def pending_audits(
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> list[dict]:
    return course_service.list_pending_audits(db)


@router.post("/course-audits/{course_id}", response_model=CourseOut, summary="审核课程（通过/驳回）")
def audit_course(
    course_id: int,
    payload: AuditRequest,
    auditor: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> dict:
    """action=approve 直接通过；action=reject 必须带 remark（否则 400 REMARK_REQUIRED）。"""
    return course_service.audit_course(db, auditor, course_id, payload.action, payload.remark)