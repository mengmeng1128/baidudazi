"""AI 鼓励性反馈：DeepSeek 可用时真调，否则（或无 Key/超时/报错）走模板兜底。

设计要点（对应验收"AI 降级可用"）：
- 任何异常都不向调用方抛错，只返回 degraded=True + 模板内容；
- 每次调用都写 ai_call_log（ok / degraded / error），便于管理员看降级率；
- 密钥只从环境变量读取，日志与响应都不包含密钥。
"""
import logging
import time
from datetime import datetime

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.teaching import AiCallLog

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "你是高校课程的助教，负责给学生作业写 2-3 句鼓励性反馈。"
    "要求：先具体指出学生做得好的地方（引用提交内容或分数线索），再给一条可操作的改进建议，"
    "语气温和、不空洞、不承诺分数、不超过 120 字，不用“祝学习进步”之类的套话。"
)


def _template_comment(score: float | None, is_late: bool, content_len: int, teacher_comment: str | None) -> str:
    """无模型时的兜底文案：按分数段 + 迟交 + 篇幅给不同句子，避免千人一面。"""
    if score is None:
        base = "你已经完成了这次作业的提交，这一步很重要。"
    elif score >= 90:
        base = "这次完成度很高，思路和表达都比较扎实。"
    elif score >= 75:
        base = "这次整体完成得不错，主要思路是对的。"
    elif score >= 60:
        base = "这次作业基本达标，关键概念已经抓住了。"
    else:
        base = "这次作业能看出你在尝试，方向可以再校准一下。"

    detail = []
    if content_len < 60 and score is not None and score < 75:
        detail.append("提交篇幅偏短，下次把推导或测试过程写出来，更容易拿到过程分。")
    elif content_len >= 300:
        detail.append("提交写得比较细，说明过程这一点很好，继续保持。")
    if is_late:
        detail.append("这次是迟交，下次提前半天动手，能留出检查时间。")
    if teacher_comment:
        detail.append(f"按老师的评语再改一遍，重点放在：{teacher_comment[:40]}。")

    return base + "".join(detail) or base


def _call_deepseek(score: float | None, is_late: bool, content: str, teacher_comment: str | None,
                   assignment_title: str) -> str:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": (
            f"作业题目：{assignment_title}\n"
            f"学生得分：{score if score is not None else '未给分'}\n"
            f"是否迟交：{'是' if is_late else '否'}\n"
            f"教师评语：{teacher_comment or '无'}\n"
            f"学生提交内容（截断）：{content[:600]}"
        )},
    ]
    resp = httpx.post(
        "https://api.deepseek.com/chat/completions",
        headers={"Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}", "Content-Type": "application/json"},
        json={"model": settings.AI_MODEL, "messages": messages, "temperature": 0.4, "max_tokens": 300},
        timeout=settings.AI_TIMEOUT_SECONDS,
    )
    resp.raise_for_status()
    data = resp.json()
    return (data["choices"][0]["message"]["content"] or "").strip()


def generate_feedback(
    db: Session,
    user_id: int,
    *,
    score: float | None,
    is_late: bool,
    content: str,
    teacher_comment: str | None,
    assignment_title: str,
) -> tuple[str, bool]:
    """返回 (反馈文案, 是否降级)。不抛异常。"""
    started = time.perf_counter()

    def _log(status: str, error_code: str | None = None, model: str | None = None) -> None:
        db.add(AiCallLog(
            user_id=user_id, scene="ai_feedback", provider="deepseek", model=model,
            latency_ms=int((time.perf_counter() - started) * 1000), status=status, error_code=error_code,
        ))
        db.commit()

    if not settings.ai_enabled:
        _log("degraded", "NO_KEY")
        return _template_comment(score, is_late, len(content), teacher_comment), True

    try:
        text = _call_deepseek(score, is_late, content, teacher_comment, assignment_title)
        if not text:
            raise ValueError("empty completion")
        _log("ok", None, settings.AI_MODEL)
        return text, False
    except httpx.TimeoutException:
        logger.warning("ai feedback timeout")
        _log("degraded", "TIMEOUT", settings.AI_MODEL)
    except httpx.HTTPStatusError as exc:
        logger.warning("ai feedback http error: %s", exc.response.status_code)
        _log("degraded", f"HTTP_{exc.response.status_code}", settings.AI_MODEL)
    except Exception as exc:  # noqa: BLE001 - 兜底：任何异常都不能影响批阅流程
        logger.warning("ai feedback failed: %s", exc)
        _log("error", type(exc).__name__, settings.AI_MODEL)

    return _template_comment(score, is_late, len(content), teacher_comment), True


def _fmt(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S")