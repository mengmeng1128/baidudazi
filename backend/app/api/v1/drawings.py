"""在线画图路由：学生提交画作 / 师生查看 / 教师评图（批次2-2）。"""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import User
from app.schemas.drawing import DrawingAiRequest, DrawingAiResult, DrawingCreate, DrawingOut, DrawingReview
from app.services import drawing_ai_service, drawing_service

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


@router.post(
    "/drawings/ai-generate",
    response_model=DrawingAiResult,
    summary="按描述一键生成图案（返回 strokes，可直接铺到画布）",
)
def ai_generate(
    payload: DrawingAiRequest,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    """不落库、不改画布：只返回笔画，学生可继续手改后再保存。

    主题按描述关键词识别（星空/森林/花/山/海浪/城市/几何/抽象）；未接模型 Key 时
    degraded=True，前端标注"算法生成"。
    """
    return drawing_ai_service.generate(db, user, payload.prompt, payload.course_id)