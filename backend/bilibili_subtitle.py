"""B 站字幕与音频提取（复用 bilibili_parser，不走 yt-dlp）。"""
import asyncio
import glob
import os
import re
import subprocess
import tempfile
import uuid
from typing import Any

import httpx
import yt_dlp

from bilibili_cookies import bilibili_cookie_hint, load_bilibili_cookies
from bilibili_parser import fetch_bilibili_stream_sync, is_bilibili_url
from summarize_config import YTDLP_COOKIE_FILE

_BILI_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.bilibili.com/",
    "Origin": "https://www.bilibili.com",
}


def _cookie_file_path() -> str | None:
    base = os.path.dirname(__file__)
    if YTDLP_COOKIE_FILE:
        p = YTDLP_COOKIE_FILE
        if not os.path.isabs(p):
            p = os.path.join(base, p)
        if os.path.isfile(p):
            return p
    for name in ("www.bilibili.com_cookies.txt", "cookies.txt"):
        p = os.path.join(base, name)
        if os.path.isfile(p):
            return p
    return None


def _subtitle_url_matches_video(sub_url: str, aid: int, cid: int) -> bool:
    """B 站 AI 字幕 CDN 路径应包含当前视频的 aid 与 cid，否则可能是错配字幕。"""
    if not sub_url or sub_url.strip() in ("/", "//", "https:///", "http:///"):
        return False
    path = sub_url
    aid_s = str(aid)
    cid_s = str(cid)
    return aid_s in path and cid_s in path


def _segments_look_valid(segments: list[dict[str, Any]], duration: int) -> bool:
    if len(segments) < 3:
        return False
    total_chars = sum(len(s.get("text") or "") for s in segments)
    if total_chars < 40:
        return False
    if duration > 30:
        max_end = max(float(s.get("end") or 0) for s in segments)
        if max_end < duration * 0.2:
            return False
    return True


def _extract_ytdlp_bilibili_subtitles(url: str) -> list[dict[str, Any]]:
    """Cookie + yt-dlp 拉取 B 站字幕（API 错配时的备选）。"""
    from subtitle_utils import parse_bilibili_subtitle_json, parse_srt, parse_vtt

    cookiefile = _cookie_file_path()
    if not cookiefile:
        return []

    with tempfile.TemporaryDirectory() as tmp:
        outtmpl = os.path.join(tmp, "%(id)s.%(ext)s")
        opts: dict[str, Any] = {
            "skip_download": True,
            "writesubtitles": True,
            "writeautomaticsub": True,
            "subtitleslangs": ["ai-zh", "zh-Hans", "zh", "zh-Hant"],
            "subtitlesformat": "srt/best",
            "outtmpl": outtmpl,
            "cookiefile": cookiefile,
            "quiet": True,
            "no_warnings": True,
            "ignoreerrors": True,
        }
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.extract_info(url, download=True)
        except Exception:
            pass

        sub_files = [
            f for f in glob.glob(os.path.join(tmp, "*"))
            if re.search(r"\.(vtt|srt|json)$", f, re.I)
        ]
        sub_files.sort(key=lambda p: (0 if "ai-zh" in p.lower() or "zh" in p.lower() else 1, p))
        for path in sub_files:
            with open(path, encoding="utf-8", errors="ignore") as f:
                content = f.read()
            lower = path.lower()
            if lower.endswith(".json"):
                segments = parse_bilibili_subtitle_json(content)
            elif lower.endswith(".srt"):
                segments = parse_srt(content)
            else:
                segments = parse_vtt(content)
            if segments:
                return segments
    return []


async def fetch_bilibili_subtitles(url: str) -> list[dict[str, Any]]:
    from bilibili_parser import _fetch_view, _resolve_bvid  # noqa: PLC0415
    from subtitle_utils import parse_bilibili_subtitle_json

    cookies = load_bilibili_cookies()
    bvid = await _resolve_bvid(url)
    view = await _fetch_view(bvid)
    cid = int(view["pages"][0]["cid"])
    aid = int(view.get("aid") or 0)
    duration = int(view.get("duration") or 0)

    apis = [
        f"https://api.bilibili.com/x/player/v2?aid={aid}&bvid={bvid}&cid={cid}",
        f"https://api.bilibili.com/x/player/v2?bvid={bvid}&cid={cid}",
    ]
    candidates: list[dict[str, Any]] = []

    for api in apis:
        async with httpx.AsyncClient(timeout=15, cookies=cookies) as client:
            resp = await client.get(api, headers=_BILI_HEADERS)
            resp.raise_for_status()
            body = resp.json()
        if body.get("code") != 0:
            continue
        subtitle = (body.get("data") or {}).get("subtitle") or {}
        items = subtitle.get("subtitles") or []
        for item in items:
            if item not in candidates:
                candidates.append(item)

    candidates.sort(
        key=lambda x: (
            0 if "zh" in (x.get("lan") or "").lower() else 1,
            0 if "ai" in (x.get("lan") or "").lower() else 1,
        ),
    )

    for item in candidates:
        sub_url = (item.get("subtitle_url") or "").strip()
        if sub_url.startswith("//"):
            sub_url = "https:" + sub_url
        if not _subtitle_url_matches_video(sub_url, aid, cid):
            continue
        async with httpx.AsyncClient(timeout=20, cookies=cookies) as client:
            resp = await client.get(sub_url, headers=_BILI_HEADERS)
            resp.raise_for_status()
            segments = parse_bilibili_subtitle_json(resp.text)
        if _segments_look_valid(segments, duration):
            return segments

    # API 字幕错配或无效 → yt-dlp + Cookie 备选
    ytdlp_segments = _extract_ytdlp_bilibili_subtitles(url)
    if _segments_look_valid(ytdlp_segments, duration):
        return ytdlp_segments

    return []


def _extract_audio_ffmpeg(video_path: str, audio_path: str) -> None:
    proc = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            video_path,
            "-vn",
            "-acodec",
            "libmp3lame",
            "-q:a",
            "6",
            audio_path,
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "ffmpeg 失败")[-500:]
        raise ValueError(f"音频提取失败：{err}")


def download_bilibili_audio(url: str, download_dir: str) -> str:
    """通过 B 站官方 API 下载低码率视频并提取 mp3，供 ASR 使用。"""
    if not is_bilibili_url(url):
        raise ValueError("不是 B 站链接")

    stream = None
    for format_id in ("bili-16", "bili-32", "bili-64"):
        try:
            stream = fetch_bilibili_stream_sync(url, format_id)
            break
        except Exception:
            continue
    if not stream or not stream.get("url"):
        raise ValueError("无法获取 B 站播放地址，该视频可能需登录或受地区限制")

    os.makedirs(download_dir, exist_ok=True)
    video_path = os.path.join(download_dir, f"bili_asr_{uuid.uuid4().hex}.mp4")
    audio_path = video_path.rsplit(".", 1)[0] + ".mp3"

    try:
        with httpx.Client(timeout=httpx.Timeout(600.0, connect=30.0), follow_redirects=True) as client:
            with client.stream("GET", stream["url"], headers=_BILI_HEADERS) as resp:
                resp.raise_for_status()
                with open(video_path, "wb") as f:
                    for chunk in resp.iter_bytes(chunk_size=1024 * 256):
                        f.write(chunk)
        _extract_audio_ffmpeg(video_path, audio_path)
        return audio_path
    finally:
        try:
            if os.path.isfile(video_path):
                os.remove(video_path)
        except OSError:
            pass


def fetch_bilibili_subtitles_sync(url: str) -> list[dict[str, Any]]:
    return asyncio.run(fetch_bilibili_subtitles(url))


def bilibili_subtitle_unavailable_message() -> str:
    cookies = load_bilibili_cookies()
    if not cookies.get("SESSDATA"):
        return bilibili_cookie_hint()
    return (
        "未能获取该 B 站视频的有效字幕（B 站 API 可能返回了错配的字幕链接）。"
        "请在 backend/.env 配置 OPENAI_API_KEY，系统将自动下载音频并用 Whisper 转写；"
        "或稍后重试 / 换有 CC 字幕的视频。"
    )
