"""AI 数字人助教：检索增强问答 + 四层防抄 + 无 Key/超时/空检索降级。

四层防抄（对应方案 8.1）：
1) 意图识别：命中"答案/帮我写/完整代码"等词 → homework_help 场景；
2) 提示词约束：作业场景的系统提示只给思路、步骤与关键概念；
3) 输出后校验：回答含代码块或"完整实现"字样 → 截断并追加引导语；
4) 交互引导：返回 tips，前端展示"先自己试一步"。

降级（验收"AI 降级可用"）：
- 未配置 Key / 模型超时 / HTTP 报错 / 检索为空 → 返回检索原文或模板，HTTP 仍 200，degraded=true；
- 每次调用都写 ai_call_log（ok / degraded / error），密钥不出现在日志与响应中。
"""
import logging
import time

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.models.ai_focus import ChatMessage, ChatSession
from app.models.entities import User
from app.models.teaching import AiCallLog
from app.services import kb_service

logger = logging.getLogger(__name__)

HOMEWORK_HINTS = ("答案", "直接给我", "帮我写", "写完整", "完整代码", "给代码", "代码给我", "直接写", "做完")
GUIDE_HINTS = ("入口", "步骤", "在哪", "操作", "怎么用", "怎么选", "怎么退", "怎么提交", "怎么查看",
               "怎么下载", "怎么报名", "怎么打卡", "去哪里")
MAX_ANSWER_CHARS = 1200

SYSTEM_QA = (
    "你是高校教务系统的数字人助教，面向学生和教师做答疑、操作引导与知识点讲解。"
    "回答要简洁、口语化，一次不超过 200 字；涉及系统操作时给出具体入口与步骤；"
    "只依据提供的课程资料回答，资料没有覆盖的内容明确说“课程资料里没有这条”，不要编造。"
)

SYSTEM_HOMEWORK = (
    "你是课程助教，学生在问作业题。你只能给思路、步骤与关键概念，"
    "禁止给出完整答案、完整代码或可直接提交的内容。"
    "先让学生说出自己的理解，再把题目拆成 2-3 个可执行的小步骤，最后留一个问题让学生自己尝试。"
    "语气鼓励，不超过 200 字。"
)


def detect_intent(question: str) -> str:
    if any(hint in question for hint in HOMEWORK_HINTS):
        return "homework_help"
    if any(hint in question for hint in GUIDE_HINTS):
        return "guide"
    return "qa"


def _tips(intent: str) -> list[str]:
    if intent == "homework_help":
        return ["先用自己的话复述题目要求", "写出第一步伪代码或推导思路", "把卡住的那一步发给我，我帮你定位"]
    if intent == "guide":
        return ["按上面的步骤操作一遍", "如果页面和描述不一致，告诉我你看到的按钮"]
    return ["可以追问更具体的问题", "回答里的来源可以点开看原文"]


def _sources(hits: list[dict]) -> list[dict]:
    return [
        {
            "doc_id": hit["doc_id"],
            "doc_title": hit["doc_title"],
            "doc_type": hit["doc_type"],
            "chunk_id": hit["chunk_id"],
            "snippet": kb_service.snippet(hit["content"]),
        }
        for hit in hits
    ]


def _fallback_answer(hits: list[dict], intent: str) -> str:
    """无模型时的兜底：优先用检索原文，检索为空则给通用指引。"""
    if hits:
        top = hits[0]
        body = top["content"].strip()
        if len(body) > 300:
            body = body[:300] + "…"
        return f"根据课程资料《{top['doc_title']}》：{body}"
    if intent == "homework_help":
        return ("我暂时没在课程资料里找到这道题的依据。建议先写出你对题意的理解，"
                "再把第一步尝试发给我，我帮你看看方向是否对。")
    return ("我暂时没在课程资料里找到对应内容。可以换个问法，或到“课程/作业”页面查看具体入口；"
            "也可以把页面上的提示文字发给我。")


def _call_model(question: str, hits: list[dict], intent: str) -> str:
    context = "\n".join(f"【{hit['doc_title']}】{hit['content'][:300]}" for hit in hits)
    system_prompt = SYSTEM_HOMEWORK if intent == "homework_help" else SYSTEM_QA
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"课程资料：\n{context}\n\n学生问题：{question}"},
    ]
    resp = httpx.post(
        "https://api.deepseek.com/chat/completions",
        headers={"Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
        json={"model": settings.AI_MODEL, "messages": messages, "temperature": 0.5, "max_tokens": 500},
        timeout=settings.AI_TIMEOUT_SECONDS,
    )
    resp.raise_for_status()
    data = resp.json()
    return (data["choices"][0]["message"]["content"] or "").strip()


def _guard_answer(answer: str, intent: str) -> str:
    """输出后校验：作业场景不得出现完整实现/代码块，超长统一截断。"""
    cleaned = (answer or "").strip()
    if intent == "homework_help":
        blocked = ("完整实现" in cleaned) or ("完整代码" in cleaned) or ("```" in cleaned)
        if blocked:
            cleaned = cleaned[:400].rstrip() + (
                "\n\n（提示：这道题需要你独立完成，我可以帮你把思路再拆细——先说说你卡在哪一步？）"
            )
    if len(cleaned) > MAX_ANSWER_CHARS:
        cleaned = cleaned[:MAX_ANSWER_CHARS].rstrip() + "…"
    return cleaned


def _get_session(db: Session, user: User, session_id: int | None, question: str) -> ChatSession:
    if session_id:
        session = db.get(ChatSession, session_id)
        if session is None or session.user_id != user.id:
            raise AppError("NOT_FOUND", "会话不存在", 404)
        return session
    session = ChatSession(user_id=user.id, scene=user.role, title=question[:30] or "新对话")
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def ask(db: Session, user: User, question: str, session_id: int | None = None) -> dict:
    started = time.perf_counter()
    intent = detect_intent(question)
    hits = kb_service.search(db, question)
    session = _get_session(db, user, session_id, question)

    def _log(status: str, error_code: str | None = None, model: str | None = None) -> None:
        db.add(AiCallLog(
            user_id=user.id, scene=f"{user.role}_qa", provider="deepseek", model=model,
            latency_ms=int((time.perf_counter() - started) * 1000), status=status, error_code=error_code,
        ))
        db.commit()

    degraded = False
    if not settings.ai_enabled:
        answer = _fallback_answer(hits, intent)
        degraded = True
        _log("degraded", "NO_KEY")
    elif not hits:
        answer = _fallback_answer(hits, intent)
        degraded = True
        _log("degraded", "NO_HIT")
    else:
        try:
            answer = _call_model(question, hits, intent)
            if not answer:
                raise ValueError("empty completion")
            _log("ok", None, settings.AI_MODEL)
        except httpx.TimeoutException:
            logger.warning("assistant timeout")
            answer = _fallback_answer(hits, intent)
            degraded = True
            _log("degraded", "TIMEOUT", settings.AI_MODEL)
        except httpx.HTTPStatusError as exc:
            logger.warning("assistant http error: %s", exc.response.status_code)
            answer = _fallback_answer(hits, intent)
            degraded = True
            _log("degraded", f"HTTP_{exc.response.status_code}", settings.AI_MODEL)
        except Exception as exc:  # noqa: BLE001 - 任何异常都不能让对话中断
            logger.warning("assistant failed: %s", exc)
            answer = _fallback_answer(hits, intent)
            degraded = True
            _log("error", type(exc).__name__, settings.AI_MODEL)

    answer = _guard_answer(answer, intent)
    sources = _sources(hits)

    db.add(ChatMessage(session_id=session.id, role="user", content=question, degraded=False))
    assistant_msg = ChatMessage(
        session_id=session.id, role="assistant", content=answer, sources=sources, degraded=degraded,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return {
        "session_id": session.id,
        "message_id": assistant_msg.id,
        "answer": answer,
        "degraded": degraded,
        "intent": intent,
        "sources": sources,
        "tips": _tips(intent),
    }


def _fmt(value) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S") if value else ""


def list_sessions(db: Session, user: User) -> list[dict]:
    counts = dict(
        db.execute(
            select(ChatMessage.session_id, func.count(ChatMessage.id))
            .join(ChatSession, ChatSession.id == ChatMessage.session_id)
            .where(ChatSession.user_id == user.id)
            .group_by(ChatMessage.session_id)
        ).all()
    )
    rows = db.execute(
        select(ChatSession).where(ChatSession.user_id == user.id)
        .order_by(ChatSession.updated_at.desc()).limit(50)
    ).scalars().all()
    return [
        {
            "id": row.id, "title": row.title, "scene": row.scene,
            "updated_at": _fmt(row.updated_at), "message_count": counts.get(row.id, 0),
        }
        for row in rows
    ]


def get_session_detail(db: Session, user: User, session_id: int) -> dict:
    session = db.get(ChatSession, session_id)
    if session is None or session.user_id != user.id:
        raise AppError("NOT_FOUND", "会话不存在", 404)
    messages = db.execute(
        select(ChatMessage).where(ChatMessage.session_id == session.id).order_by(ChatMessage.id)
    ).scalars().all()
    return {
        "id": session.id,
        "title": session.title,
        "scene": session.scene,
        "messages": [
            {
                "id": msg.id, "role": msg.role, "content": msg.content,
                "degraded": msg.degraded, "sources": msg.sources or [],
                "created_at": _fmt(msg.created_at),
            }
            for msg in messages
        ],
    }