"""班级空间的请求/响应契约。"""
from pydantic import BaseModel, Field


class CheckinCreate(BaseModel):
    title: str = Field(default="课堂签到", min_length=1, max_length=64)
    minutes: int = Field(default=10, ge=1, le=60, description="签到有效分钟数")


class CheckinRecordOut(BaseModel):
    student_id: int
    student_no: str
    name: str
    checked_at: str


class CheckinOut(BaseModel):
    id: int
    course_id: int
    course_name: str
    title: str
    code: str
    opened_at: str
    closes_at: str
    is_open: bool
    total: int
    checked: int
    my_checked: bool = False
    records: list[CheckinRecordOut] = Field(default_factory=list)


class CheckinRequest(BaseModel):
    code: str = Field(min_length=4, max_length=8, description="教师公布的 4 位签到码")


class CheckinResult(BaseModel):
    checkin_id: int
    checked: bool
    checked_at: str
    checked_count: int


class RollcallCandidate(BaseModel):
    student_id: int
    student_no: str
    name: str
    class_name: str


class RollcallCreate(BaseModel):
    student_id: int
    result: str = Field(description="present / absent / late")


class RollcallOut(BaseModel):
    id: int
    course_id: int
    student_id: int
    student_no: str
    name: str
    result: str
    created_at: str


class QuestionCreate(BaseModel):
    content: str = Field(min_length=1, max_length=1000)


class AnswerCreate(BaseModel):
    answer: str = Field(min_length=1, max_length=2000)


class QuestionOut(BaseModel):
    id: int
    course_id: int
    student_id: int
    student_no: str
    student_name: str
    content: str
    status: str
    answer: str = ""
    answered_at: str = ""
    created_at: str


class DiscussionCreate(BaseModel):
    content: str = Field(min_length=1, max_length=1000)


class DiscussionOut(BaseModel):
    id: int
    course_id: int
    user_id: int
    author_name: str
    role: str
    content: str
    created_at: str