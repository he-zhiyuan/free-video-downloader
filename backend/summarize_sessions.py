"""AI 总结对话会话（内存存储，MVP 不落库）。"""
import time
import uuid
from typing import Any

_SESSIONS: dict[str, dict[str, Any]] = {}
_TTL_SECONDS = 3600


def create_session(
    *,
    url: str,
    title: str,
    platform: str,
    segments: list[dict[str, Any]],
    plain_text: str,
    summary: str,
    outline: list[dict[str, Any]],
    mindmap: dict[str, Any],
) -> str:
    session_id = str(uuid.uuid4())
    _SESSIONS[session_id] = {
        "url": url,
        "title": title,
        "platform": platform,
        "segments": segments,
        "plain_text": plain_text,
        "summary": summary,
        "outline": outline,
        "mindmap": mindmap,
        "messages": [],
        "created_at": time.time(),
    }
    _cleanup_expired()
    return session_id


def get_session(session_id: str) -> dict[str, Any] | None:
    session = _SESSIONS.get(session_id)
    if not session:
        return None
    if time.time() - session["created_at"] > _TTL_SECONDS:
        _SESSIONS.pop(session_id, None)
        return None
    return session


def append_message(session_id: str, role: str, content: str) -> None:
    session = get_session(session_id)
    if not session:
        raise KeyError("会话不存在或已过期")
    session["messages"].append({"role": role, "content": content})


def _cleanup_expired() -> None:
    now = time.time()
    expired = [sid for sid, s in _SESSIONS.items() if now - s["created_at"] > _TTL_SECONDS]
    for sid in expired:
        _SESSIONS.pop(sid, None)
