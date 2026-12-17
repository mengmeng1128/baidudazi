"""课程视频的请求/响应契约。"""
from pydantic import BaseModel, Field


class VideoCreate(BaseModel):
    title: str = Field(min_length=1, max_length=128)
    url: str = Field(min_length=1, max_length=255, description="上传接口返回的 /uploads/xxx.mp4")
    size_bytes: int = Field(default=0, ge=0)
    content_type: str = Field(default="video/mp4", max_length=64)


class VideoOut(BaseModel):
    id: int
    course_id: int
    course_name: str
    title: str
    url: str
    size_bytes: int
    size_mb: float
    content_type: str
    created_at: str
    author_name: str