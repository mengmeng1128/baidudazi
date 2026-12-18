"""课程资料路由：教师登记课件/教案/试卷的外链，学生在已选课里查看。"""
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import User
from app.schemas.resource import ResourceBulkCreate, ResourceCreate, ResourceOut, ResourceUpdate
from app.services import resource_service

router = APIRouter(tags=["课程资料"])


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