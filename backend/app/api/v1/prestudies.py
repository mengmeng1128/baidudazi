"""课前预习路由：课程维度列表/发布/修改 + 学生「我的预习」+ 标记已读。

路径口径与方案一致：课程子资源挂在 /courses/{id}/prestudies 下，学生聚合视图独立在 /prestudies/my。
"""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import User
from app.schemas.prestudy import PrestudyCreate, PrestudyOut, PrestudyUpdate, ReadResult
from app.services import prestudy_service

router = APIRouter(tags=["课前预习"])


@router.get("/prestudies/my", response_model=list[PrestudyOut], summary="我的预习（学生，跨课程）")
def my_prestudies(
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> list[dict]:
    """只返回已选课程的预习，含 is_read；按发布时间倒序，最多 50 条。"""
    return prestudy_service.list_my(db, user)


@router.get("/courses/{course_id}/prestudies", response_model=list[PrestudyOut], summary="课程的预习任务")
def list_course_prestudies(
    course_id: int,
    user: User = Depends(require_roles("student", "teacher", "admin")),
    db: Session = Depends(get_db),
) -> list[dict]:
    """学生看已选课程（未选 403 NOT_ENROLLED）；教师看自己的课（他人课程 403）；管理员放行。"""
    return prestudy_service.list_for_course(db, user, course_id)


@router.post(
    "/courses/{course_id}/prestudies",
    response_model=PrestudyOut,
    status_code=status.HTTP_201_CREATED,
    summary="教师发布预习",
)
def create_prestudy(
    course_id: int,
    payload: PrestudyCreate,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    return prestudy_service.create(db, user, course_id, payload)


@router.patch("/prestudies/{prestudy_id}", response_model=PrestudyOut, summary="教师修改预习")
def update_prestudy(
    prestudy_id: int,
    payload: PrestudyUpdate,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    """只传需要改的字段；deadline 传空字符串表示清除时间。"""
    return prestudy_service.update(db, user, prestudy_id, payload)


@router.post("/prestudies/{prestudy_id}/read", response_model=ReadResult, summary="标记预习已读（学生）")
def mark_pread(
    prestudy_id: int,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    """幂等：重复调用返回首次阅读时间。未选课 403 NOT_ENROLLED。"""
    return prestudy_service.mark_read(db, user, prestudy_id)