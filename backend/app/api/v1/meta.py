"""基础数据：字典（院系/专业/学期）与健康检查。"""
from fastapi import APIRouter, Depends
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.constants import SEMESTERS
from app.db.session import get_db
from app.models.entities import Dept, Major, User

router = APIRouter(prefix="/meta", tags=["基础数据"])


@router.get("/dicts", summary="院系/专业/学期字典")
def dicts(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> dict:
    depts = db.scalars(select(Dept).order_by(Dept.id)).all()
    majors = db.scalars(select(Major).order_by(Major.id)).all()
    return {
        "depts": [{"id": d.id, "code": d.code, "name": d.name} for d in depts],
        "majors": [{"id": m.id, "dept_id": m.dept_id, "code": m.code, "name": m.name} for m in majors],
        "semesters": SEMESTERS,
    }


@router.get("/public-dicts", summary="院系/专业字典（注册页用，无需登录）")
def public_dicts(db: Session = Depends(get_db)) -> dict:
    """注册页要在登录前选专业/院系，故单独开放；只给 id/code/name，不含任何个人信息。"""
    depts = db.scalars(select(Dept).order_by(Dept.id)).all()
    majors = db.scalars(select(Major).order_by(Major.id)).all()
    return {
        "depts": [{"id": d.id, "code": d.code, "name": d.name} for d in depts],
        "majors": [{"id": m.id, "dept_id": m.dept_id, "code": m.code, "name": m.name} for m in majors],
    }


@router.get("/health", summary="健康检查（部署自检，无需登录）")
def health(db: Session = Depends(get_db)) -> dict:
    """db 表示数据库连通性；ai 只反映是否配置了 Key，不实际调用模型。"""
    try:
        db.execute(text("SELECT 1"))
        db_status = "ok"
    except SQLAlchemyError:
        db_status = "error"

    return {
        "db": db_status,
        "ai": "ok" if settings.ai_enabled else "degraded",
        "version": "0.1.0-d1",
    }