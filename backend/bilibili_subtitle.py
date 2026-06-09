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

from bilibili_cookies import (
    bilibili_cookie_expired_hint,
    bilibili_cookie_hint,
    is_bilibili_logged_in,
    load_bilibili_cookies,
)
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


def _normalize_subtitle_url(sub_url: str) -> str:
    sub_url = (sub_url or "").strip()
    if sub_url.startswith("//"):
        sub_url = "https:" + sub_url
    return sub_url


def _subtitle_url_usable(sub_url: str) -> bool:
    if not sub_url or sub_url in ("https:///", "http:///"):
        return False
    return sub_url.startswith("http://") or sub_url.startswith("https://")


def _subtitle_url_matches_video(sub_url: str, aid: int, cid: int) -> bool:
    """路径含 aid+cid 时优先采用；新 CDN 链接可能不含，需靠内容校验。"""
    if not _subtitle_url_usable(sub_url):
        return False
    aid_s = str(aid)
    cid_s = str(cid)
    return aid_s in sub_url and cid_s in sub_url


def _is_legacy_mismatched_subtitle_url(sub_url: str) -> bool:
    """旧 /player/v2 常返回 ai_subtitle/prod 错链，内容与当前视频无关。"""
    return "ai_subtitle/prod/" in (sub_url or "")


def _subtitle_candidate_score(item: dict[str, Any], aid: int, cid: int) -> int:
    sub_url = _normalize_subtitle_url(item.get("subtitle_url") or "")
    lan = (item.get("lan") or "").lower()
    score = 0
    if lan in ("zh-cn", "zh-hans"):
        score += 30
    elif "zh" in lan:
        score += 20
    if _subtitle_url_matches_video(sub_url, aid, cid):
        score += 50
    elif "/bfs/subtitle/" in sub_url:
        score += 20
    if _subtitle_url_usable(sub_url):
        score += 5
    if _is_legacy_mismatched_subtitle_url(sub_url):
        score -= 200
    return score


def _player_subtitle_api_urls(aid: int, bvid: str, cid: int) -> list[str]:
    """仅使用 wbi/v2；旧 /player/v2 会返回错配字幕链接。"""
    return [
        f"https://api.bilibili.com/x/player/wbi/v2?bvid={bvid}&cid={cid}",
        f"https://api.bilibili.com/x/player/wbi/v2?aid={aid}&cid={cid}",
    ]


def _segments_duration_fit(segments: list[dict[str, Any]], duration: int) -> float:
    """字幕时间轴与视频时长的吻合度，越高越好。"""
    if not segments or duration <= 0:
        return 0.0
    max_end = max(float(s.get("end") or 0) for s in segments)
    if max_end <= 0:
        return 0.0
    ratio = max_end / duration
    if ratio < 0.08:
        return 0.0
    if ratio > 1.2:
        return 0.0
    return 1.0 - min(abs(ratio - 1.0), 1.0)


def _segments_look_valid(segments: list[dict[str, Any]], duration: int) -> bool:
    if len(segments) < 2:
        return False
    total_chars = sum(len(s.get("text") or "") for s in segments)
    if total_chars < 20:
        return False
    return _segments_duration_fit(segments, duration) > 0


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
    from bilibili_parser import _fetch_view, _resolve_bvid, resolve_bilibili_page  # noqa: PLC0415
    from subtitle_utils import parse_bilibili_subtitle_json

    cookies = load_bilibili_cookies()
    bvid = await _resolve_bvid(url)
    view = await _fetch_view(bvid)
    page = resolve_bilibili_page(view, url)
    cid = int(page["cid"])
    aid = int(view.get("aid") or 0)
    duration = int(page.get("duration") or view.get("duration") or 0)

    candidates: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    for api in _player_subtitle_api_urls(aid, bvid, cid):
        async with httpx.AsyncClient(timeout=15, cookies=cookies) as client:
            resp = await client.get(api, headers=_BILI_HEADERS)
            resp.raise_for_status()
            body = resp.json()
        if body.get("code") != 0:
            continue
        subtitle = (body.get("data") or {}).get("subtitle") or {}
        items = subtitle.get("subtitles") or []
        for item in items:
            sub_url = _normalize_subtitle_url(item.get("subtitle_url") or "")
            if not sub_url or sub_url in seen_urls:
                continue
            if _is_legacy_mismatched_subtitle_url(sub_url):
                continue
            seen_urls.add(sub_url)
            candidates.append(item)

    candidates.sort(key=lambda x: _subtitle_candidate_score(x, aid, cid), reverse=True)

    best_segments: list[dict[str, Any]] = []
    best_fit = 0.0

    for item in candidates:
        sub_url = _normalize_subtitle_url(item.get("subtitle_url") or "")
        if not _subtitle_url_usable(sub_url):
            continue
        async with httpx.AsyncClient(timeout=20, cookies=cookies) as client:
            resp = await client.get(sub_url, headers=_BILI_HEADERS)
            resp.raise_for_status()
            segments = parse_bilibili_subtitle_json(resp.text)
        if not _segments_look_valid(segments, duration):
            continue
        fit = _segments_duration_fit(segments, duration)
        if fit > best_fit:
            best_fit = fit
            best_segments = segments

    if best_segments:
        return best_segments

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
    if not is_bilibili_logged_in():
        return bilibili_cookie_expired_hint()
    whisper_hint = (
        "也可在 backend/.env 配置 OPENAI_API_KEY，系统将自动下载音频并用 Whisper 转写。"
        if not os.getenv("OPENAI_API_KEY")
        else ""
    )
    return (
        "未能获取该 B 站视频的有效字幕。"
        "请确认 backend 目录下 B 站 Cookie 未过期（需含 SESSDATA，建议重新从浏览器导出）；"
        "或换一条带 CC/AI 字幕的视频后重试。"
        + whisper_hint
    )
