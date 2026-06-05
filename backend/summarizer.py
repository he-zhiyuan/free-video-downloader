"""DeepSeek LLM 总结、思维导图与对话（OpenAI 兼容 API）。"""
import json
import re
from collections.abc import AsyncIterator
from typing import Any

import httpx

from subtitle_utils import segments_to_timestamped_text
from summarize_config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL

_MAX_TRANSCRIPT_CHARS = 120_000


def _ensure_api_key() -> None:
    if not DEEPSEEK_API_KEY:
        raise ValueError(
            "未配置 DEEPSEEK_API_KEY。请在 backend/.env 中设置后重启服务。"
        )


def _truncate_transcript(text: str) -> str:
    if len(text) <= _MAX_TRANSCRIPT_CHARS:
        return text
    head = text[: _MAX_TRANSCRIPT_CHARS // 2]
    tail = text[-_MAX_TRANSCRIPT_CHARS // 2 :]
    return head + "\n\n...[内容过长，中间部分已省略]...\n\n" + tail


def _parse_json_block(raw: str) -> dict[str, Any]:
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start : end + 1])
        raise


def _build_summary_prompt(
    *,
    title: str,
    platform: str,
    transcript: str,
) -> list[dict[str, str]]:
    return [
        {
            "role": "system",
            "content": (
                "你是专业的视频内容分析助手。根据转录文本生成结构化总结。"
                "必须输出合法 JSON，不要输出 markdown 代码块外的任何文字。"
            ),
        },
        {
            "role": "user",
            "content": (
                f"视频标题：{title}\n平台：{platform}\n\n"
                f"转录文本：\n{transcript}\n\n"
                "请输出 JSON，格式如下：\n"
                "{\n"
                '  "summary": "200-500字的核心总结",\n'
                '  "outline": [\n'
                '    {"title": "章节名", "timestamp": "MM:SS 或 HH:MM:SS", "points": ["要点1", "要点2"]}\n'
                "  ],\n"
                '  "mindmap": {\n'
                '    "title": "视频主题",\n'
                '    "children": [\n'
                '      {"title": "分支", "children": [{"title": "子节点"}]}\n'
                "    ]\n"
                "  }\n"
                "}\n"
                "要求：outline 3-8 个章节；mindmap 2-3 层；要点简洁准确。"
            ),
        },
    ]


async def _stream_chat(messages: list[dict[str, str]]) -> AsyncIterator[str]:
    _ensure_api_key()
    url = f"{DEEPSEEK_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": messages,
        "stream": True,
        "temperature": 0.3,
    }
    async with httpx.AsyncClient(timeout=httpx.Timeout(600.0, connect=30.0)) as client:
        async with client.stream("POST", url, headers=headers, json=payload) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line or not line.startswith("data: "):
                    continue
                data = line[6:].strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    continue
                delta = (chunk.get("choices") or [{}])[0].get("delta") or {}
                content = delta.get("content")
                if content:
                    yield content


async def _complete_chat(messages: list[dict[str, str]]) -> str:
    parts: list[str] = []
    async for piece in _stream_chat(messages):
        parts.append(piece)
    return "".join(parts)


async def generate_summary_package(
    *,
    title: str,
    platform: str,
    segments: list[dict[str, Any]],
) -> AsyncIterator[tuple[str, Any]]:
    """
    生成总结，yield (event_type, data)。
    event_type: summary_done | mindmap
    """
    transcript = _truncate_transcript(segments_to_timestamped_text(segments))
    messages = _build_summary_prompt(title=title, platform=platform, transcript=transcript)

    buffer = ""
    async for piece in _stream_chat(messages):
        buffer += piece

    parsed = _parse_json_block(buffer)
    summary = parsed.get("summary") or buffer
    outline = parsed.get("outline") or []
    mindmap = parsed.get("mindmap") or {"title": title, "children": []}

    yield ("summary_done", {"summary": summary, "outline": outline})
    yield ("mindmap", {"root": mindmap})


async def chat_about_video(
    *,
    title: str,
    platform: str,
    plain_text: str,
    summary: str,
    history: list[dict[str, str]],
    user_message: str,
) -> AsyncIterator[str]:
    _ensure_api_key()
    context = _truncate_transcript(plain_text)
    system = (
        f"你是视频内容问答助手。基于以下视频信息回答用户问题。\n"
        f"标题：{title}\n平台：{platform}\n\n"
        f"视频总结：\n{summary}\n\n"
        f"完整转录（参考）：\n{context[:8000]}\n\n"
        "若问题与视频无关，请礼貌说明。回答简洁准确，可引用时间戳。"
    )
    messages: list[dict[str, str]] = [{"role": "system", "content": system}]
    for msg in history[-10:]:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": user_message})

    async for piece in _stream_chat(messages):
        yield piece
