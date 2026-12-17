"""班级分组与作业分发契约（批次3-3）。"""
from pydantic import BaseModel, Field


class ClassCreate(BaseModel):
    name: str = Field(min_length=1, max_length=32, description="分组名，如「1 班」")
    note: str | None = Field(default=None, max_length=200, description="备注，可选")
    student_ids: list[int] = Field(min_length=1, description="成员 student_id 列表，必须已选本课")


class ClassMemberOut(BaseModel):
    student_id: int
    student_no: str
    name: str


class ClassOut(BaseModel):
    id: int
    name: str
    note: str | None
    member_count: int
    members: list[ClassMemberOut]
    created_at: str


class DistributeRequest(BaseModel):
    class_ids: list[int] = Field(default_factory=list, description="目标班级 id；空数组 = 撤销分发（全课可见）")


class TargetOut(BaseModel):
    class_id: int
    name: str
    member_count: int


class DistributeResult(BaseModel):
    assignment_id: int
    visible_to_all: bool
    targets: list[TargetOut]