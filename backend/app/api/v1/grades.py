"""成绩与预警路由。"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.entities import User
from app.schemas.teaching import (
    AlertSummary,
    CourseGradeItem,
    GradeBatchRequest,
    GradeBatchResult,
    MyGradeSummary,
)
from app.services import grade_service

router = APIRouter(tags=["成绩"])


@router.get("/grades/my", response_model=MyGradeSummary, summary="我的成绩（学生）")
def my_grades(
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
) -> dict:
    """返回明细 + 平均分 + 总学分 + 预警门数（总评 < 60 计入）。"""
    return grade_service.my_grades(db, user)


@router.get("/courses/{course_id}/grades", response_model=list[CourseGradeItem],
            summary="课程成绩名单（教师/管理员）")
def course_grades(
    course_id: int,
    user: User = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
) -> list[dict]:
    """包含已选但未录成绩的学生（usual/exam/final 为 null），便于一次录完。"""
    return grade_service.course_grades(db, user, course_id)


@router.put("/courses/{course_id}/grades", response_model=GradeBatchResult, summary="批量录入成绩")
def batch_upsert(
    course_id: int,
    payload: GradeBatchRequest,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    """逐条 upsert：已选课学生写入（无记录则新建），未选课的学生进 failed 并给原因。
    总评由数据库生成列计算，本接口不接收 final。"""
    return grade_service.batch_upsert(db, user, course_id, payload)


@router.get("/grades/alerts", response_model=AlertSummary, summary="成绩预警（低于阈值）")
def alerts(
    course_id: int | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """学生：自己的预警课程；教师：本人课程（可带 course_id）；管理员：全局。阈值默认 60。"""
    return grade_service.alerts(db, user, course_id)