"""课程 / 审核 / 选课的请求与响应模型。字段名与 docs/api.md 一致。"""
from typing import Literal

from pydantic import BaseModel, Field


class CourseCreate(BaseModel):
    code: str = Field(min_length=2, max_length=32, description="课程号，同学期内唯一")
    name: str = Field(min_length=2, max_length=64)
    dept_id: int
    semester: str = Field(min_length=4, max_length=16, description="如 2026-2027-1")
    credit: float = Field(gt=0, le=20, description="学分，1 位小数")
    hours: int = Field(gt=0, le=200)
    capacity: int = Field(default=40, ge=1, le=500)
    description: str | None = Field(default=None, max_length=1000)
    schedule_text: str | None = Field(default=None, max_length=64, description="如 周一 3-4 节 · 教三201")
    submit: bool = Field(default=True, description="true=直接提交审核(pending)；false=存草稿(draft)")


class CourseUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=64)
    credit: float | None = Field(default=None, gt=0, le=20)
    hours: int | None = Field(default=None, gt=0, le=200)
    capacity: int | None = Field(default=None, ge=1, le=500)
    description: str | None = Field(default=None, max_length=1000)
    schedule_text: str | None = Field(default=None, max_length=64)
    status: Literal["draft", "pending"] | None = Field(
        default=None, description="教师仅可在 draft/rejected 上改为 pending（重新提交审核）"
    )


class CourseOut(BaseModel):
    id: int
    code: str
    name: str
    dept_id: int
    dept_name: str
    teacher_id: int
    teacher_name: str
    semester: str
    credit: float
    hours: int
    capacity: int
    enrolled: int
    remain: int
    status: str
    reject_reason: str | None = None
    description: str | None = None
    schedule_text: str | None = None
    is_enrolled: bool = Field(default=False, description="仅学生视角有意义")
    can_enroll: bool = Field(default=False, description="仅学生视角有意义")


class AuditRequest(BaseModel):
    action: Literal["approve", "reject"]
    remark: str | None = Field(default=None, max_length=255, description="reject 时必填")


class AuditOut(BaseModel):
    course_id: int
    code: str
    name: str
    teacher_name: str
    credit: float
    capacity: int
    enrolled: int
    semester: str
    created_at: str


class EnrollmentOut(BaseModel):
    enrollment_id: int
    course_id: int
    code: str
    name: str
    credit: float
    teacher_name: str
    semester: str
    schedule_text: str | None = None
    status: str
    selected_at: str


class EnrollResult(BaseModel):
    enrollment_id: int
    course: CourseOut
    remaining: int


class CourseStudentOut(BaseModel):
    student_id: int
    student_no: str
    name: str
    class_name: str
    major_name: str
    enrolled_at: str