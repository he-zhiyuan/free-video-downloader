"""AI 视频总结 API 路由（SSE）。"""
import asyncio
import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from summary_access import require_summary_access
from downloader import normalize_url
from subtitle_extractor import extract_subtitles
from summarize_config import SUMMARIZE_MAX_DURATION
from summarize_sessions import append_message, create_session, get_session
from summarizer import chat_about_video, generate_summary_package

router = APIRouter(prefix="/api", tags=["summarize"])


class SummarizeRequest(BaseModel):
    url: str
    title: str = "未知标题"
    duration: int = 0
    platform: str = "Unknown"


class SummarizeChatRequest(BaseModel):
    session_id: str
    message: str = Field(..., min_length=1, max_length=2000)


def _sse_event(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def _run_summarize_stream(req: SummarizeRequest):
    url = normalize_url(req.url)
    if req.duration and req.duration > SUMMARIZE_MAX_DURATION:
        yield _sse_event(
            "error",
            {
                "message": (
                    f"视频时长超过限制（{SUMMARIZE_MAX_DURATION // 60} 分钟），"
                    "请换较短的视频或调整 SUMMARIZE_MAX_DURATION。"
                )
            },
        )
        return

    try:
        yield _sse_event("status", {"stage": "extracting_subtitles"})
        loop = asyncio.get_event_loop()
        subtitle_result = await loop.run_in_executor(None, extract_subtitles, url)
        segments = subtitle_result["segments"]
        yield _sse_event(
            "transcript",
            {"segments": segments, "source": subtitle_result["source"]},
        )

        yield _sse_event("status", {"stage": "summarizing"})
        summary_text = ""
        outline: list[dict[str, Any]] = []
        mindmap: dict[str, Any] = {"title": req.title, "children": []}

        async for event_type, payload in generate_summary_package(
            title=req.title,
            platform=req.platform,
            segments=segments,
        ):
            if event_type == "summary_done":
                summary_text = payload.get("summary") or summary_text
                outline = payload.get("outline") or []
                yield _sse_event("summary_done", payload)
            elif event_type == "mindmap":
                mindmap = payload.get("root") or mindmap
                yield _sse_event("mindmap", payload)

        yield _sse_event("status", {"stage": "ready"})
        session_id = create_session(
            url=url,
            title=req.title,
            platform=req.platform,
            segments=segments,
            plain_text=subtitle_result["plain_text"],
            summary=summary_text,
            outline=outline,
            mindmap=mindmap,
        )
        yield _sse_event("session", {"session_id": session_id})
        yield _sse_event("done", {})
    except Exception as exc:
        yield _sse_event("error", {"message": str(exc)})


async def _run_chat_stream(session_id: str, message: str):
    session = get_session(session_id)
    if not session:
        yield _sse_event("error", {"message": "会话不存在或已过期，请重新生成总结"})
        return

    try:
        append_message(session_id, "user", message)
        reply_parts: list[str] = []
        async for piece in chat_about_video(
            title=session["title"],
            platform=session["platform"],
            plain_text=session["plain_text"],
            summary=session["summary"],
            history=session["messages"][:-1],
            user_message=message,
        ):
            reply_parts.append(piece)
            yield _sse_event("chat_delta", {"text": piece})

        full_reply = "".join(reply_parts)
        append_message(session_id, "assistant", full_reply)
        yield _sse_event("chat_done", {"message": full_reply})
        yield _sse_event("done", {})
    except Exception as exc:
        yield _sse_event("error", {"message": str(exc)})


@router.post("/summarize")
async def summarize_video(req: SummarizeRequest, _user=Depends(require_summary_access)):
    return StreamingResponse(
        _run_summarize_stream(req),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/summarize/chat")
async def summarize_chat(req: SummarizeChatRequest):
    if not get_session(req.session_id):
        raise HTTPException(status_code=404, detail={"success": False, "error": "会话不存在或已过期"})
    return StreamingResponse(
        _run_chat_stream(req.session_id, req.message.strip()),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


def register_summarize_routes(app) -> None:
    """挂载总结路由到 FastAPI 应用（开闭原则扩展点）。"""
    app.include_router(router)
