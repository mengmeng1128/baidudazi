"""AI 情绪树洞业务逻辑（批次3-1）。

规则：
- 学生只能给自己已选课程埋心事；内容 4-500 字；branch 限 trunk/branch/leaf，mood 限五种；
- 新建即 pending，只有本人与管理员能看到原文；管理员审核通过后本课教师可见（匿名展示）；
- AI 先回一句：有模型 Key 走 DeepSeek，无 Key / 超时 / HTTP 错 / 空回复一律降级为模板并标 ai_degraded；
- 教师介入只对 approved 生效；管理员驳回必须给理由。
"""
from datetime import datetime

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.models.course import Course, Enrollment
from app.models.entities import User
from app.models.mood import MoodWhisper
from app.repositories import course_repo, user_repo
from app.services import course_service

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
ACTIVE_ENROLLMENT = "selected"
BRANCHES = {"trunk", "branch", "leaf"}
MOODS = {"calm", "joy", "anxious", "sad", "angry"}
MAX_LIST = 50

AI_TEMPLATES = {
    "calm": "谢谢你愿意把这份平静留在这里。平稳的日子也值得被记住，愿你继续保持自己的节奏。",
    "joy": "看到你开心，我也替你高兴。把这份好心情记下来，下次低落时回来看看它。",
    "anxious": "会紧张说明你在意。试试把担心的事写成三条待办，先做最小的那一条；也可以去「专注」里给自己 10 分钟。",
    "sad": "难过的时候不用硬撑。先照顾好自己的身体，喝点水、出去走一走；如果这种低落持续几天，建议找老师或学校心理中心聊聊。",
    "angry": "生气是正常的反应。先把想说的话写在这里，等情绪落下来再看一遍，往往更清楚自己要什么。",
}

MOOD_PROMPT = """你是一位温和的班主任助理，学生刚在「情绪树洞」里写下心事。
心情：{mood}
内容：{content}

请用中文回应 80-120 字：先共情、不评判、不下诊断；再给一个具体可做的小建议（呼吸、把任务拆小、找可信任的人聊聊等）。
如果内容里出现自伤或自杀倾向，必须温和而明确地建议立刻联系学校心理中心或身边可信任的人，紧急时拨打 120 或当地心理援助热线。
不要讲大道理，不要说教。"""


def _fmt(value: datetime | None) -> str:
    return value.strftime(TIME_FORMAT) if value else ""


def _student_id(db: Session, user: User) -> int:
    sid = user_repo.get_student_profile_id(db, user.id)
    if sid is None:
        raise AppError("FORBIDDEN", "当前账号没有学生档案", 403)
    return sid


def _course(db: Session, course_id: int) -> Course:
    course = course_repo.get_course(db, course_id)
    if course is None:
        raise AppError("NOT_FOUND", "课程不存在", 404)
    return course


def _enrolled(db: Session, student_id: int, course_id: int) -> bool:
    row = db.execute(
        select(Enrollment.id).where(
            Enrollment.student_id == student_id,
            Enrollment.course_id == course_id,
            Enrollment.status == ACTIVE_ENROLLMENT,
        )
    ).first()
    return row is not None


def _ai_reply(mood: str, content: str) -> tuple[str, bool]:
    """返回 (回应文本, 是否降级)。任何异常都不抛，保证埋心事成功。"""
    template = AI_TEMPLATES.get(mood, AI_TEMPLATES["calm"])
    if not settings.DEEPSEEK_API_KEY.strip():
        return template, True
    try:
        resp = httpx.post(
            "https://api.deepseek.com/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.AI_MODEL,
                "messages": [{"role": "user", "content": MOOD_PROMPT.format(mood=mood, content=content)}],
                "temperature": 0.6,
                "max_tokens": 300,
            },
            timeout=settings.AI_TIMEOUT_SECONDS,
        )
        resp.raise_for_status()
        text = (resp.json()["choices"][0]["message"]["content"] or "").strip()
        if text:
            return text, False
        return template, True
    except (httpx.HTTPError, KeyError, IndexError, ValueError, TypeError):
        return template, True


def _to_out(obj: MoodWhisper, course_name: str, *, teacher_name: str = "", mine: bool = False) -> dict:
    return {
        "id": obj.id,
        "course_id": obj.course_id,
        "course_name": course_name,
        "branch": obj.branch,
        "slot": obj.slot,
        "mood": obj.mood,
        "content": obj.content,
        "status": obj.status,
        "reject_reason": obj.reject_reason or "",
        "ai_reply": obj.ai_reply or "",
        "teacher_reply": obj.teacher_reply or "",
        "teacher_name": teacher_name,
        "created_at": _fmt(obj.created_at),
        "reviewed_at": _fmt(obj.reviewed_at),
        "mine": mine,
        "ai_degraded": False,
        "is_resolved": bool(obj.is_resolved),
        "star_color": obj.star_color or "",
        "star_pos": obj.star_pos or "",
        "resolved_at": _fmt(obj.resolved_at),
    }


def create_whisper(db: Session, user: User, payload) -> dict:
    course = _course(db, payload.course_id)
    sid = _student_id(db, user)
    if not _enrolled(db, sid, payload.course_id):
        raise AppError("NOT_ENROLLED", "还没选这门课，不能往这棵树上埋心事", 403)
    if payload.branch not in BRANCHES:
        raise AppError("INVALID_BRANCH", "埋藏位置只能是 trunk / branch / leaf", 400)
    if payload.mood not in MOODS:
        raise AppError("INVALID_MOOD", "心情只能是 calm / joy / anxious / sad / angry", 400)

    reply, degraded = _ai_reply(payload.mood, payload.content.strip())
    obj = MoodWhisper(
        course_id=payload.course_id,
        student_id=sid,
        branch=payload.branch,
        slot=payload.slot,
        mood=payload.mood,
        content=payload.content.strip(),
        status="pending",
        ai_reply=reply,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    out = _to_out(obj, course.name, mine=True)
    out["ai_degraded"] = degraded
    return out


def list_my(db: Session, user: User) -> list[dict]:
    sid = _student_id(db, user)
    rows = db.execute(
        select(MoodWhisper, Course.name)
        .join(Course, Course.id == MoodWhisper.course_id)
        .where(MoodWhisper.student_id == sid)
        .order_by(MoodWhisper.created_at.desc(), MoodWhisper.id.desc())
        .limit(MAX_LIST)
    ).all()
    return [_to_out(obj, course_name, mine=True) for obj, course_name in rows]


def list_for_course(db: Session, user: User, course_id: int) -> list[dict]:
    course = _course(db, course_id)
    course_service.assert_owner(db, user, course)
    rows = db.execute(
        select(MoodWhisper)
        .where(MoodWhisper.course_id == course_id, MoodWhisper.status == "approved")
        .order_by(MoodWhisper.created_at.desc(), MoodWhisper.id.desc())
        .limit(MAX_LIST)
    ).scalars().all()
    teacher_names = {
        t.id: t.real_name
        for t in db.execute(select(User).where(User.id.in_([r.teacher_id for r in rows if r.teacher_id]))).scalars()
    } if any(r.teacher_id for r in rows) else {}
    return [_to_out(obj, course.name, teacher_name=teacher_names.get(obj.teacher_id or 0, "")) for obj in rows]


def teacher_reply(db: Session, user: User, whisper_id: int, payload) -> dict:
    obj = db.get(MoodWhisper, whisper_id)
    if obj is None:
        raise AppError("NOT_FOUND", "这条心事不存在", 404)
    course = _course(db, obj.course_id)
    course_service.assert_owner(db, user, course)
    if obj.status != "approved":
        raise AppError("WHISPER_NOT_APPROVED", "这条心事还没通过审核，暂不可回复", 409)
    obj.teacher_reply = payload.reply.strip()
    obj.teacher_id = user.id
    db.commit()
    db.refresh(obj)
    return _to_out(obj, course.name, teacher_name=user.real_name)


def admin_list(db: Session, user: User, status_filter: str | None = None) -> list[dict]:
    stmt = (
        select(MoodWhisper, Course.name)
        .join(Course, Course.id == MoodWhisper.course_id)
        .order_by(MoodWhisper.created_at.desc(), MoodWhisper.id.desc())
        .limit(MAX_LIST)
    )
    if status_filter:
        if status_filter not in {"pending", "approved", "rejected"}:
            raise AppError("INVALID_STATUS", "状态只能是 pending / approved / rejected", 400)
        stmt = stmt.where(MoodWhisper.status == status_filter)
    rows = db.execute(stmt).all()
    return [_to_out(obj, course_name) for obj, course_name in rows]


def admin_review(db: Session, user: User, whisper_id: int, payload) -> dict:
    obj = db.get(MoodWhisper, whisper_id)
    if obj is None:
        raise AppError("NOT_FOUND", "这条心事不存在", 404)
    if payload.status not in {"approved", "rejected"}:
        raise AppError("INVALID_STATUS", "审核结果只能是 approved / rejected", 400)
    reason = (payload.reject_reason or "").strip()
    if payload.status == "rejected" and not reason:
        raise AppError("REASON_REQUIRED", "驳回必须写明理由", 400)
    obj.status = payload.status
    obj.reject_reason = reason or None
    obj.reviewed_by = user.id
    obj.reviewed_at = datetime.now()
    db.commit()
    db.refresh(obj)
    course = _course(db, obj.course_id)
    return _to_out(obj, course.name)


def _default_star_pos(whisper_id: int) -> str:
    """为星星稳定分配天空位置（同一 id 每次一致，横向铺开避让）。"""
    az = (whisper_id * 37) % 100
    alt = 16 + (whisper_id * 53) % 64
    return f"{az}:{alt}"


def resolve_whisper(db: Session, user: User, whisper_id: int, payload) -> dict:
    """把心事放下：树上那颗球升起，变成天上的一颗星；可重复调用改色/挪位置。"""
    obj = db.get(MoodWhisper, whisper_id)
    if obj is None:
        raise AppError("NOT_FOUND", "这条心事不存在", 404)
    sid = _student_id(db, user)
    if obj.student_id != sid:
        raise AppError("FORBIDDEN", "只能放自己的心事", 403)
    color = (payload.color or "").strip() or "#FFD86B"
    pos = (payload.star_pos or "").strip() or obj.star_pos or _default_star_pos(obj.id)
    if ":" not in pos:
        raise AppError("INVALID_STAR_POS", "星星位置格式应为 az:alt（0-100 百分比）", 400)
    obj.is_resolved = True
    obj.star_color = color
    obj.star_pos = pos
    if obj.resolved_at is None:
        obj.resolved_at = datetime.now()
    db.commit()
    db.refresh(obj)
    course = _course(db, obj.course_id)
    return _to_out(obj, course.name, mine=True)