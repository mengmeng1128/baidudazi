"""课程视频路由：教师登记视频 / 已选课学生观看（批次2-3）。"""
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import User
from app.schemas.video import VideoCreate, VideoOut
from app.services import video_service

router = APIRouter(tags=["课程视频"])


@router.get("/courses/{course_id}/videos", response_model=list[VideoOut], summary="课程视频列表")
def list_videos(
    course_id: int,
    user: User = Depends(require_roles("student", "teacher")),
    db: Session = Depends(get_db),
) -> list[dict]:
    """学生限已选课（403 NOT_ENROLLED）；教师限自己课程（403 FORBIDDEN）。"""
    return video_service.list_videos(db, user, course_id)


@router.post(
    "/courses/{course_id}/videos",
    response_model=VideoOut,
    status_code=status.HTTP_201_CREATED,
    summary="教师登记课程视频（先调 /uploads 拿地址）",
)
def create_video(
    course_id: int,
    payload: VideoCreate,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    """url 必须 /uploads/ 下的 mp4/webm，否则 400 INVALID_VIDEO_URL；超 50MB 413 VIDEO_TOO_LARGE。"""
    return video_service.create_video(db, user, course_id, payload)