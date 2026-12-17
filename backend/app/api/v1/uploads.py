"""文件上传：作业配图 + 课程视频（批次1-1 / 2-3）。

边界（课程设计演示口径）：
- 图片：jpg / jpeg / png / webp，单文件 ≤ 5MB；
- 视频：mp4 / webm，单文件 ≤ 50MB；
- 存到 backend/uploads/{uuid}.{ext}，返回相对地址 /uploads/xxx，前端拼域名访问；
- 不解析内容、不做转码；生产环境应接对象存储并做病毒扫描与配额。
"""
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, UploadFile

from app.api.deps import get_current_user
from app.core.config import BACKEND_DIR
from app.core.errors import AppError
from app.models.entities import User

router = APIRouter(tags=["上传"])

UPLOAD_DIR: Path = BACKEND_DIR / "uploads"
IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
VIDEO_TYPES = {"video/mp4": ".mp4", "video/webm": ".webm"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_VIDEO_BYTES = 50 * 1024 * 1024
# 兼容旧引用
ALLOWED_TYPES = IMAGE_TYPES
MAX_BYTES = MAX_IMAGE_BYTES


@router.post("/uploads", summary="上传文件（图片 ≤5MB / 视频 ≤50MB）")
async def upload_file(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
) -> dict:
    """登录用户均可上传；返回的 url 可直接存进作业 image_urls 或视频登记接口。"""
    ext = IMAGE_TYPES.get(file.content_type)
    kind = "image"
    limit = MAX_IMAGE_BYTES
    if ext is None:
        ext = VIDEO_TYPES.get(file.content_type)
        kind = "video"
        limit = MAX_VIDEO_BYTES
    if ext is None:
        raise AppError("UNSUPPORTED_TYPE", "只支持 JPG / PNG / WEBP 图片，或 MP4 / WEBM 视频", 415)

    data = await file.read()
    if not data:
        raise AppError("EMPTY_FILE", "文件为空", 400)
    if len(data) > limit:
        raise AppError("FILE_TOO_LARGE", f"{'图片' if kind == 'image' else '视频'}不能超过 {limit // (1024 * 1024)}MB", 413)

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{ext}"
    (UPLOAD_DIR / filename).write_bytes(data)

    return {
        "url": f"/uploads/{filename}",
        "size": len(data),
        "content_type": file.content_type,
        "kind": kind,
        "uploaded_by": user.username,
    }