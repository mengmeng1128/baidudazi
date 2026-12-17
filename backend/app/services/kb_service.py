"""知识检索：关键词命中打分（演示规模，切片量级小，Python 侧打分足够）。

为什么不引向量库：课程设计要求"轻量 RAG（FAQ 切片入 MySQL，关键词检索）"，
切片总量在数百条以内，全量取出打分成本可忽略；生产规模再换 FULLTEXT / 向量索引。

打分口径：
- 问题切成中文 2~4 字片段与英文/数字词；
- 命中 keywords 列 +3，命中 content +1；
- 得分 > 0 才计入，按分数降序取前 N；
- 命中的切片 hit_count +1（用于演示"热点问题"）。
"""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ai_focus import KbChunk, KbDoc

STOPWORDS = {
    "怎么", "什么", "如何", "为什么", "可以", "能不能", "请问", "一下", "我的", "这个", "那个",
    "哪些", "是否", "我们", "你们", "就是", "还是", "不是", "已经", "需要", "是不是", "有没有",
}
_CLEAN_RE = re.compile(r"[^\u4e00-\u9fa5A-Za-z0-9]+")


def tokenize(question: str) -> set[str]:
    """把问题切成 2~4 字中文片段 + 英文/数字词，过滤停用词。"""
    tokens: set[str] = set()
    for seg in _CLEAN_RE.split(question):
        if not seg:
            continue
        if seg.isascii():
            if len(seg) >= 2:
                tokens.add(seg.lower())
            continue
        for size in (4, 3, 2):
            for i in range(len(seg) - size + 1):
                piece = seg[i:i + size]
                if piece not in STOPWORDS:
                    tokens.add(piece)
    return tokens


def search(db: Session, question: str, limit: int = 3) -> list[dict]:
    """返回 [{chunk_id, doc_id, doc_title, doc_type, content, score}]，按分数降序。"""
    tokens = tokenize(question)
    if not tokens:
        return []

    rows = db.execute(
        select(KbChunk.id, KbChunk.doc_id, KbChunk.content, KbChunk.keywords,
               KbDoc.title, KbDoc.doc_type)
        .join(KbDoc, KbDoc.id == KbChunk.doc_id)
        .where(KbDoc.is_active.is_(True))
        .limit(300)
    ).all()

    scored: list[dict] = []
    for chunk_id, doc_id, content, keywords, doc_title, doc_type in rows:
        keyword_text = (keywords or "").lower()
        content_lower = content.lower()
        score = 0
        for token in tokens:
            if token in keyword_text:
                score += 3
            if token in content_lower:
                score += 1
        if score > 0:
            scored.append({
                "chunk_id": chunk_id,
                "doc_id": doc_id,
                "doc_title": doc_title,
                "doc_type": doc_type,
                "content": content,
                "score": score,
            })

    scored.sort(key=lambda item: item["score"], reverse=True)
    top = scored[:limit]

    if top:
        ids = [item["chunk_id"] for item in top]
        for chunk in db.query(KbChunk).filter(KbChunk.id.in_(ids)).all():
            chunk.hit_count = (chunk.hit_count or 0) + 1
        db.commit()

    return top


def snippet(text: str, size: int = 60) -> str:
    """切片摘录：截断到指定字数，保留可读前缀。"""
    text = (text or "").strip()
    return text if len(text) <= size else text[:size] + "…"