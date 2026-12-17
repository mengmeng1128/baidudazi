"""学生画像路由（批次3-2）：按课程给教师聚合每位学生的成绩 / 作业 / 专注 / 签到 / 树洞。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import User
from app.services import profile_service

router = APIRouter(tags=["学生画像"])


@router.get("/courses/{course_id}/student-profiles", summary="课程学生画像（教师）")
def student_profiles(
    course_id: int,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> list[dict]:
    """返回该课每个在选学生一行：总评、作业提交/缺失/迟到、本月专注分钟、签到次数、树洞条数、是否预警。"""
    return profile_service.build_profiles(db, user, course_id)