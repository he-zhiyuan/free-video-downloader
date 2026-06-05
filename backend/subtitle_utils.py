"""字幕/转录文本解析工具。"""
import json
import re
from typing import Any


def format_timestamp(seconds: float) -> str:
    s = max(0, int(seconds))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    if h:
        return f"{h}:{m:02d}:{sec:02d}"
    return f"{m}:{sec:02d}"


def _vtt_time_to_seconds(raw: str) -> float:
    raw = raw.strip()
    parts = raw.split(":")
    if len(parts) == 3:
        h, m, s = parts
        return int(h) * 3600 + int(m) * 60 + float(s.replace(",", "."))
    if len(parts) == 2:
        m, s = parts
        return int(m) * 60 + float(s.replace(",", "."))
    return float(raw.replace(",", "."))


def parse_vtt(content: str) -> list[dict[str, Any]]:
    """解析 WebVTT 为带时间戳片段列表。"""
    text = content.replace("\r\n", "\n").strip()
    if text.startswith("\ufeff"):
        text = text[1:]
    blocks = re.split(r"\n\n+", text)
    segments: list[dict[str, Any]] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
        if not lines or lines[0].upper().startswith("WEBVTT"):
            continue
        if lines[0].isdigit():
            lines = lines[1:]
        if not lines:
            continue
        timing = lines[0]
        if "-->" not in timing:
            continue
        start_raw, end_raw = timing.split("-->", 1)
        start = _vtt_time_to_seconds(start_raw.strip())
        end = _vtt_time_to_seconds(end_raw.strip().split()[0])
        body_lines = lines[1:]
        body = re.sub(r"<[^>]+>", "", " ".join(body_lines)).strip()
        if body:
            segments.append({"start": start, "end": end, "text": body})
    return segments


def parse_srt(content: str) -> list[dict[str, Any]]:
    """解析 SRT 为带时间戳片段列表。"""
    text = content.replace("\r\n", "\n").strip()
    blocks = re.split(r"\n\n+", text)
    segments: list[dict[str, Any]] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
        if len(lines) < 2:
            continue
        if lines[0].isdigit():
            lines = lines[1:]
        if not lines or "-->" not in lines[0]:
            continue
        start_raw, end_raw = lines[0].split("-->", 1)
        start = _vtt_time_to_seconds(start_raw.strip())
        end = _vtt_time_to_seconds(end_raw.strip().split()[0])
        body = " ".join(lines[1:]).strip()
        if body:
            segments.append({"start": start, "end": end, "text": body})
    return segments


def parse_bilibili_subtitle_json(content: str) -> list[dict[str, Any]]:
    """解析 B 站字幕 JSON。"""
    data = json.loads(content)
    body = data.get("body") or []
    segments: list[dict[str, Any]] = []
    for item in body:
        text = (item.get("content") or "").strip()
        if not text:
            continue
        start = float(item.get("from") or 0)
        end = float(item.get("to") or start)
        segments.append({"start": start, "end": end, "text": text})
    return segments


def segments_to_plain_text(segments: list[dict[str, Any]]) -> str:
    return "\n".join(s["text"] for s in segments if s.get("text"))


def segments_to_timestamped_text(segments: list[dict[str, Any]]) -> str:
    lines = []
    for seg in segments:
        ts = format_timestamp(seg.get("start") or 0)
        lines.append(f"[{ts}] {seg.get('text', '')}")
    return "\n".join(lines)
