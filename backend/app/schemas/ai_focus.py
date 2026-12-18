"""助教与专注萌宠的请求 / 响应模型。字段名与 docs/api.md 保持一致。"""
from pydantic import BaseModel, Field

from app.core.constants import FOCUS_MAX_PLANNED_MINUTES, FOCUS_MIN_PLANNED_MINUTES


# ---------- AI 助教 ----------
class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500, description="学生/教师的自然语言问题")
    session_id: int | None = Field(default=None, description="续用已有会话；为空则新建")


class SourceItem(BaseModel):
    doc_id: int
    doc_title: str
    doc_type: str
    chunk_id: int
    snippet: str = Field(description="命中的切片摘录，前端用于展示来源")


class AskResult(BaseModel):
    session_id: int
    message_id: int
    answer: str
    degraded: bool = Field(description="true 表示未调用模型（无 Key/超时/检索为空），答案来自检索原文或模板")
    intent: str = Field(description="qa 答疑 / guide 操作引导 / homework_help 作业提示")
    sources: list[SourceItem] = Field(default_factory=list)
    tips: list[str] = Field(default_factory=list, description="下一步引导，防直接抄答案")


class SessionItem(BaseModel):
    id: int
    title: str
    scene: str
    updated_at: str
    message_count: int = 0


class MessageItem(BaseModel):
    id: int
    role: str
    content: str
    degraded: bool = False
    sources: list[SourceItem] = Field(default_factory=list)
    created_at: str


class SessionDetail(BaseModel):
    id: int
    title: str
    scene: str
    messages: list[MessageItem]


# ---------- 专注萌宠 ----------
class FocusStartRequest(BaseModel):
    planned_minutes: int = Field(
        ge=FOCUS_MIN_PLANNED_MINUTES,
        le=FOCUS_MAX_PLANNED_MINUTES,
        description="自由设置专注时长，服务端时间戳为准",
    )


class FocusStartResult(BaseModel):
    session_id: int
    planned_minutes: int
    started_at: str
    server_now: str
    ends_at: str
    today_effective_seconds: int
    daily_cap_seconds: int
    remaining_cap_seconds: int


class HeartbeatResult(BaseModel):
    session_id: int
    status: str
    server_now: str
    elapsed_seconds: int
    remaining_seconds: int
    leave_count: int


class LeaveRequest(BaseModel):
    away_seconds: int = Field(default=0, ge=0, le=3600, description="本次离开时长，服务端按上限截断后累加")


class LeaveResult(BaseModel):
    session_id: int
    leave_count: int
    away_seconds: int


class OutfitItem(BaseModel):
    id: str
    name: str
    exp_required: int
    unlocked: bool
    wearing: bool


class AccessoryItem(BaseModel):
    slot: str
    slot_name: str
    id: str
    name: str
    exp_required: int
    unlocked: bool
    wearing: bool


class PetState(BaseModel):
    nickname: str
    exp: int
    stage: str
    stage_name: str
    species: str = "dog"
    species_name: str = "小狗"
    outfit: str = "none"
    outfit_name: str = "不着装"
    next_stage: str | None = None
    next_threshold: int | None = None
    to_next: int | None = Field(default=None, description="距离下一阶段还差多少成长值")
    outfits: list[OutfitItem] = Field(default_factory=list, description="衣服柜：解锁与穿戴状态")
    accessories: dict[str, str] = Field(default_factory=dict, description="当前配饰 slot -> item")
    accessory_items: list[AccessoryItem] = Field(default_factory=list, description="配饰库：按槽位列出解锁与穿戴")


class PetSpeciesRequest(BaseModel):
    species: str = Field(description="dog / cat / sheep")


class PetOutfitRequest(BaseModel):
    outfit_id: str = Field(description="衣服 code，如 scarf；none 表示不着装")


class PetAccessoryRequest(BaseModel):
    slot: str = Field(description="配饰槽位：hat / neck / ear / eye")
    item: str = Field(description="配饰 code，如 beanie；none 表示摘下该槽")


class FocusFinishResult(BaseModel):
    session_id: int
    status: str
    planned_seconds: int
    elapsed_seconds: int
    away_seconds: int
    leave_count: int
    penalty_ratio: float
    effective_seconds: int
    earned_points: int
    capped: bool = Field(description="true 表示当日触发 180 分钟封顶，成长值被截断")
    counted: bool = Field(description="false 表示未计分（不足 60 秒 / 超单日次数 / 已结算）")
    reason: str | None = Field(default=None, description="未计分原因：TOO_SHORT / SESSION_LIMIT / ALREADY_FINISHED")
    streak_days: int = 0
    checked_in: bool = False
    pet: PetState
    summary: str


class TodayStat(BaseModel):
    stat_date: str
    effective_seconds: int
    session_count: int
    points_earned: int
    cap_applied: bool
    is_checked_in: bool
    streak_days: int
    daily_cap_seconds: int


class FocusStatus(BaseModel):
    today: TodayStat
    pet: PetState
    running: FocusStartResult | None = None