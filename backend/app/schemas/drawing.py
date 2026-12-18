"""在线画图作品的请求/响应契约。"""
from pydantic import BaseModel, Field


class DrawingCreate(BaseModel):
    title: str = Field(min_length=1, max_length=64)
    strokes: str = Field(
        min_length=2,
        max_length=200_000,
        description="笔画 JSON 字符串：[{c:'#c96a3d',w:3,p:[[x,y],...]}]，前端 canvas 序列化后直接传",
    )


class DrawingReview(BaseModel):
    review: str = Field(min_length=1, max_length=1000, description="教师评语")


class DrawingAiRequest(BaseModel):
    prompt: str = Field(min_length=2, max_length=100, description="想要画什么，例如：星空下的山")
    course_id: int


class DrawingAiResult(BaseModel):
    strokes: str
    title: str
    theme: str = ""
    degraded: bool = True


class DrawingOut(BaseModel):
    id: int
    course_id: int
    course_name: str
    student_id: int
    student_no: str
    student_name: str
    title: str
    strokes: str
    review: str = ""
    reviewed_at: str = ""
    created_at: str
    is_reviewed: bool = False