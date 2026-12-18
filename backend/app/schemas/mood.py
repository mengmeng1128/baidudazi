"""情绪树洞的请求/响应契约。"""
from pydantic import BaseModel, Field


class WhisperCreate(BaseModel):
    course_id: int
    content: str = Field(min_length=4, max_length=500, description="心事内容，4-500 字")
    branch: str = Field(default="leaf", description="埋在哪里：trunk / branch / leaf")
    slot: int = Field(default=0, ge=0, le=7, description="树上位置 0-7")
    mood: str = Field(default="calm", description="calm / joy / anxious / sad / angry")


class WhisperOut(BaseModel):
    id: int
    course_id: int
    course_name: str
    branch: str
    slot: int
    mood: str
    content: str
    status: str
    reject_reason: str = ""
    ai_reply: str = ""
    teacher_reply: str = ""
    teacher_name: str = ""
    created_at: str
    reviewed_at: str = ""
    # 学生视角：是否自己的（教师/管理端一律匿名展示）
    mine: bool = False
    ai_degraded: bool = Field(default=False, description="true 表示 AI 回应走了模板（未配置模型 Key）")


class AdminReviewRequest(BaseModel):
    status: str = Field(description="approved / rejected")
    reject_reason: str | None = Field(default=None, max_length=128)


class TeacherReplyRequest(BaseModel):
    reply: str = Field(min_length=2, max_length=500)