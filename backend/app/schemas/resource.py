"""课程资料的请求/响应契约。"""
from pydantic import BaseModel, Field


class ResourceCreate(BaseModel):
    title: str = Field(min_length=1, max_length=128, description="资料标题，例如 第1章 概述（PPT）")
    kind: str = Field(default="link", max_length=16, description="ppt/pdf/doc/video/link/other")
    url: str = Field(min_length=8, max_length=512, description="网盘分享链接或外链，必须 http(s)")
    description: str | None = Field(default=None, max_length=255, description="可选说明，例如提取码")


class ResourceUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=128)
    kind: str | None = Field(default=None, max_length=16)
    url: str | None = Field(default=None, min_length=8, max_length=512)
    description: str | None = Field(default=None, max_length=255)


class ResourceOut(BaseModel):
    id: int
    course_id: int
    course_name: str
    title: str
    kind: str
    url: str
    description: str
    created_at: str
    author_name: str


class ResourceBulkCreate(BaseModel):
    """一次导入多条：老师整包资源按标题批量登记，最多 50 条。"""

    items: list[ResourceCreate] = Field(min_length=1, max_length=50)