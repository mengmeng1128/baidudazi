"""在线画图路由：学生提交画作 / 师生查看 / 教师评图（批次2-2）。"""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import User
from app.schemas.drawing import DrawingCreate, DrawingOut, DrawingReview
from app.services import drawing_service

router = APIRouter(tags=["在线画图"])


@router.get("/courses/{course_id}/drawings", response_model=list[DrawingOut], summary="课程画作（学生看自己 / 教师看全部）")
def list_drawings(
    course_id: int,
    user: User = Depends(require_roles("student", "teacher")),
    db: Session = Depends(get_db),
) -> list[dict]:
    return drawing_service.list_drawings(db, user, course_id)


@router.post(
    "/courses/{course_id}/drawings",
    response_model=DrawingOut,
    status_code=status.HTTP_201_CREATED,
    summary="学生保存画作",
)
def save_drawing(
    course_id: int,
    payload: DrawingCreate,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    """strokes 为笔画 JSON；非法 JSON 或缺坐标 400 INVALID_STROKES；未选课 403 NOT_ENROLLED。"""
    return drawing_service.save_drawing(db, user, course_id, payload)


@router.post("/drawings/{drawing_id}/review", response_model=DrawingOut, summary="教师评图")
def review_drawing(
    drawing_id: int,
    payload: DrawingReview,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    return drawing_service.review_drawing(db, user, drawing_id, payload)