"""作业 / 提交 / 批阅 / 成绩的请求与响应模型。字段名与 docs/api.md 一致。"""
from pydantic import BaseModel, Field


# ---------- 作业 ----------
class AssignmentCreate(BaseModel):
    course_id: int
    title: str = Field(min_length=1, max_length=128)
    content: str = Field(min_length=1, max_length=5000, description="作业要求；助教据此做引导式提示")
    deadline: str = Field(description="截止时间，格式 YYYY-MM-DD HH:MM:SS")


class AssignmentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=128)
    content: str | None = Field(default=None, min_length=1, max_length=5000)
    deadline: str | None = None


class AssignmentOut(BaseModel):
    id: int
    course_id: int
    course_name: str
    title: str
    content: str
    deadline: str
    created_at: str
    # 学生视角
    submitted: bool = False
    is_late: bool = False
    status: str | None = Field(default=None, description="submitted / reviewed；未提交为空")
    score: float | None = None
    teacher_comment: str | None = None
    ai_comment: str | None = None
    images: list[str] = Field(default_factory=list, description="我自己这次提交的配图")
    # 教师视角
    submitted_count: int = 0
    pending_count: int = 0


class SubmitRequest(BaseModel):
    content_text: str = Field(min_length=1, max_length=20000)
    image_urls: list[str] = Field(
        default_factory=list, max_length=6,
        description="先调 POST /uploads 上传，再把返回的 /uploads/xxx 相对地址放进来（最多 6 张）",
    )


class SubmitResult(BaseModel):
    submission_id: int
    is_late: bool
    status: str
    submitted_at: str
    images: list[str] = Field(default_factory=list, description="本次提交的配图（重提交为整体替换后结果）")


class SubmissionOut(BaseModel):
    submission_id: int
    student_id: int
    student_no: str
    name: str
    class_name: str
    content_text: str
    images: list[str] = Field(default_factory=list, description="学生提交的配图相对地址")
    submitted_at: str
    is_late: bool
    status: str
    score: float | None = None
    teacher_comment: str | None = None
    ai_comment: str | None = None
    ai_status: str = "none"


class ReviewRequest(BaseModel):
    score: float = Field(ge=0, le=100)
    teacher_comment: str | None = Field(default=None, max_length=2000)
    ai_comment: str | None = Field(default=None, max_length=2000, description="教师可改写 AI 草稿后随批阅提交")


class ReviewResult(BaseModel):
    submission_id: int
    status: str
    score: float
    teacher_comment: str | None = None
    ai_comment: str | None = None


class AIFeedbackResult(BaseModel):
    ai_comment: str
    degraded: bool = Field(description="true 表示未调用模型（无 Key/超时），内容来自模板兜底")
    source: str = Field(description="deepseek / template")


# ---------- 成绩 ----------
class MyGradeItem(BaseModel):
    course_id: int
    code: str
    name: str
    credit: float
    teacher_name: str
    usual: float | None = None
    exam: float | None = None
    final: float | None = None
    is_warning: bool = False


class MyGradeSummary(BaseModel):
    items: list[MyGradeItem]
    avg_score: float | None = None
    total_credit: float = 0
    warning_count: int = 0


class CourseGradeItem(BaseModel):
    student_id: int
    student_no: str
    name: str
    class_name: str
    usual: float | None = None
    exam: float | None = None
    final: float | None = None
    is_warning: bool = False


class GradeItemIn(BaseModel):
    student_id: int
    usual: float | None = Field(default=None, ge=0, le=100)
    exam: float | None = Field(default=None, ge=0, le=100)


class GradeBatchRequest(BaseModel):
    items: list[GradeItemIn] = Field(min_length=1, max_length=200)


class GradeFailItem(BaseModel):
    student_id: int
    reason: str


class GradeBatchResult(BaseModel):
    updated: int
    failed: list[GradeFailItem]


class AlertItem(BaseModel):
    course_id: int
    course_name: str
    student_id: int | None = None
    student_no: str | None = None
    name: str | None = None
    final: float
    threshold: float


class AlertSummary(BaseModel):
    items: list[AlertItem]
    threshold: float
    count: int