"""管理员审核契约（批次3-4）：评论审核 + 身份审核。"""
from pydantic import BaseModel, Field


class IdentityOut(BaseModel):
    id: int
    username: str
    real_name: str
    role: str
    reason: str | None
    status: str
    reject_reason: str | None
    created_at: str
    reviewed_at: str


class ReviewIdentityRequest(BaseModel):
    approve: bool = Field(description="true=通过，false=驳回（必须给 reason）")
    reason: str | None = Field(default=None, max_length=200)


class CommentOut(BaseModel):
    type: str = Field(description="question 提问 / discussion 讨论")
    id: int
    course_id: int
    course_name: str
    author_no: str
    author_name: str
    content: str
    hidden: bool
    created_at: str


class HideCommentRequest(BaseModel):
    type: str = Field(description="question / discussion")
    id: int
    hidden: bool = Field(description="true=隐藏（前端列表不再展示），false=恢复")


class HideCommentResult(BaseModel):
    type: str
    id: int
    hidden: bool