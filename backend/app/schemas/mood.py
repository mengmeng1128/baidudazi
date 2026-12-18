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
    # —— 放下之后：树上消失、天上成星 ——
    is_resolved: bool = False
    star_color: str = ""
    star_pos: str = ""
    resolved_at: str = ""


class ResolveRequest(BaseModel):
    """把心事放下：树上那颗球升空变成一颗星。"""

    color: str = Field(default="#FFD86B", pattern=r"^#[0-9A-Fa-f]{6}$", description="星星颜色，#RRGGBB")
    star_pos: str | None = Field(
        default=None, max_length=32, description="星星位置 az:alt（水平 0-100 : 高度 0-100），留空由服务端按 id 稳定分配"
    )


class AdminReviewRequest(BaseModel):
    status: str = Field(description="approved / rejected")
    reject_reason: str | None = Field(default=None, max_length=128)


class TeacherReplyRequest(BaseModel):
    reply: str = Field(min_length=2, max_length=500)