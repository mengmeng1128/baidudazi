"""选课路由（学生）。"""
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import User
from app.schemas.course import EnrollResult, EnrollmentOut
from app.services import course_service

router = APIRouter(prefix="/enrollments", tags=["选课"])


@router.get("/my", response_model=list[EnrollmentOut], summary="我的选课")
def my_enrollments(
    semester: str | None = Query(default=None),
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> list[dict]:
    return course_service.list_my_enrollments(db, user, semester)


@router.post("", response_model=EnrollResult, status_code=status.HTTP_201_CREATED, summary="选课")
def enroll(
    course_id: int = Query(..., description="课程 id"),
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    """三重校验：课程必须 approved（否则 409 COURSE_NOT_OPEN）、不能重复选（409 ALREADY_ENROLLED）、
    人数不超容量（409 COURSE_FULL）。返回最新余量。"""
    return course_service.enroll(db, user, course_id)


@router.delete("/{enrollment_id}", status_code=status.HTTP_204_NO_CONTENT, summary="退课")
def drop(
    enrollment_id: int,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> Response:
    """退课保留记录（status=dropped），可再次选回。"""
    course_service.drop_enrollment(db, user, enrollment_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)