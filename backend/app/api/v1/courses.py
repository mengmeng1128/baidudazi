"""课程路由：列表 / 详情 / 建课 / 修改 / 归档 / 学生名单。"""
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.entities import User
from app.schemas.course import CourseCreate, CourseOut, CourseStudentOut, CourseUpdate
from app.services import course_service

router = APIRouter(prefix="/courses", tags=["课程"])


@router.get("", response_model=list[CourseOut], summary="课程列表（按角色过滤）")
def list_courses(
    semester: str | None = Query(default=None, description="如 2026-2027-1"),
    keyword: str | None = Query(default=None, description="按课程名或课程号模糊搜索"),
    status: str | None = Query(default=None, description="仅教师/管理员可用：draft/pending/approved/rejected/archived"),
    mine: bool = Query(default=False, description="教师用：true=只看自己任课的课程"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """学生只看到 approved；教师默认看自己全部状态，mine=false 时看全校 approved；管理员看全量。"""
    return course_service.list_courses(db, user, semester=semester, keyword=keyword, status=status, mine=mine)


@router.get("/{course_id}", response_model=CourseOut, summary="课程详情")
def get_course(
    course_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """学生视角附带 is_enrolled / can_enroll；未通过审核的课程对学生返回 404。"""
    return course_service.get_course_detail(db, user, course_id)


@router.post("", response_model=CourseOut, status_code=status.HTTP_201_CREATED, summary="教师建课")
def create_course(
    payload: CourseCreate,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    """submit=true（默认）建课即进入待审核；submit=false 存为草稿。"""
    return course_service.create_course(db, user, payload)


@router.patch("/{course_id}", response_model=CourseOut, summary="修改课程")
def update_course(
    course_id: int,
    payload: CourseUpdate,
    user: User = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
) -> dict:
    """教师只能改自己的 draft/rejected 课程；传 status=pending 表示改完重新提交审核。"""
    return course_service.update_course(db, user, course_id, payload)


@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT, summary="归档课程（管理员）")
def archive_course(
    course_id: int,
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> Response:
    course_service.archive_course(db, course_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{course_id}/students", response_model=list[CourseStudentOut], summary="课程学生名单")
def course_students(
    course_id: int,
    user: User = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
) -> list[dict]:
    return course_service.get_course_students(db, user, course_id)