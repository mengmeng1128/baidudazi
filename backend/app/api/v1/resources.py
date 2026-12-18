"""课程资料路由：教师登记课件/教案/试卷的外链，学生在已选课里查看。"""
from urllib.parse import quote

import httpx
from fastapi import APIRouter, Depends, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from starlette.background import BackgroundTask

from app.api.deps import get_current_user_flexible, require_roles
from app.core.errors import AppError
from app.db.session import get_db
from app.models.entities import User
from app.schemas.resource import ResourceBulkCreate, ResourceCreate, ResourceOut, ResourceUpdate
from app.services import resource_service

router = APIRouter(tags=["课程资料"])

CHUNK = 64 * 1024
KIND_EXT = {"ppt": "pptx", "pdf": "pdf", "doc": "doc", "video": "mp4"}


def _safe_ext(url: str, kind: str) -> str:
    tail = url.rsplit("/", 1)[-1]
    if "." in tail:
        ext = tail.rsplit(".", 1)[-1].lower()
        if ext.isalnum() and len(ext) <= 5:
            return ext
    return KIND_EXT.get(kind, "bin")


def _content_disposition(title: str, ext: str) -> str:
    """中文标题用 filename*（RFC 5987），另给 ASCII 兜底名避免旧浏览器乱码。"""
    pretty = quote(f"{title}.{ext}")
    return f'attachment; filename="resource.{ext}"; filename*=UTF-8\'\'{pretty}'


@router.get("/courses/{course_id}/resources", response_model=list[ResourceOut], summary="课程资料列表")
def list_resources(
    course_id: int,
    user: User = Depends(require_roles("student", "teacher", "admin")),
    db: Session = Depends(get_db),
) -> list[dict]:
    """学生限已选课（403 NOT_ENROLLED）；教师限自己课程（403 FORBIDDEN）；管理员只读。"""
    return resource_service.list_resources(db, user, course_id)


@router.post(
    "/courses/{course_id}/resources",
    response_model=ResourceOut,
    status_code=status.HTTP_201_CREATED,
    summary="教师登记一条课程资料",
)
def create_resource(
    course_id: int,
    payload: ResourceCreate,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    """url 必须 http(s)，否则 400 INVALID_RESOURCE_URL；kind 非法 400 INVALID_RESOURCE_KIND。"""
    return resource_service.create_resource(db, user, course_id, payload)


@router.post(
    "/courses/{course_id}/resources/bulk",
    response_model=list[ResourceOut],
    status_code=status.HTTP_201_CREATED,
    summary="批量导入课程资料（最多 50 条）",
)
def bulk_create_resources(
    course_id: int,
    payload: ResourceBulkCreate,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> list[dict]:
    """把整包资源一次登记；任一条校验失败整批回滚，不会写入半截。"""
    return resource_service.bulk_create(db, user, course_id, payload.items)


@router.patch("/resources/{resource_id}", response_model=ResourceOut, summary="修改课程资料")
def update_resource(
    resource_id: int,
    payload: ResourceUpdate,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> dict:
    return resource_service.update_resource(db, user, resource_id, payload)


@router.delete("/resources/{resource_id}", status_code=status.HTTP_204_NO_CONTENT, summary="删除课程资料")
def delete_resource(
    resource_id: int,
    user: User = Depends(require_roles("teacher")),
    db: Session = Depends(get_db),
) -> Response:
    resource_service.delete_resource(db, user, resource_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/resources/{resource_id}/download", summary="中转下载课程资料")
def download_resource(
    resource_id: int,
    user: User = Depends(get_current_user_flexible),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """后端代取文件再流给浏览器：用户只访问本站域名，绕开 GitHub 资源域被网络挡。

    - 权限同列表：学生须已选课、教师须本人课程、管理员只读；
    - 不落盘：64KB 分块边读边发，287MB 教材也不会占满免费实例内存；
    - 新窗口打开带不了 Authorization，用 ?token= 兜底（演示版可接受）。
    """
    obj = resource_service.get_download_resource(db, user, resource_id)
    client = httpx.Client(timeout=httpx.Timeout(30.0, read=600.0), follow_redirects=True)
    try:
        upstream = client.send(client.build_request("GET", obj.url), stream=True)
    except httpx.HTTPError as exc:
        client.close()
        raise AppError("DOWNLOAD_UPSTREAM_FAILED", "下载源连不上，请稍后重试", 502) from exc
    if upstream.status_code >= 400:
        upstream.close()
        client.close()
        raise AppError("DOWNLOAD_UPSTREAM_STATUS", f"下载源返回 {upstream.status_code}", 502)

    headers = {"Content-Disposition": _content_disposition(obj.title, _safe_ext(obj.url, obj.kind))}
    if upstream.headers.get("content-length"):
        headers["Content-Length"] = upstream.headers["content-length"]

    def _close() -> None:
        upstream.close()
        client.close()

    return StreamingResponse(
        upstream.iter_bytes(CHUNK),
        media_type=upstream.headers.get("content-type", "application/octet-stream"),
        headers=headers,
        background=BackgroundTask(_close),
    )