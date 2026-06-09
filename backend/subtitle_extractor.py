"""视频字幕/转录提取（独立模块，不修改 downloader）。"""
import glob
import os
import re
import tempfile
from typing import Any

import httpx
import yt_dlp

from bilibili_parser import is_bilibili_url
from bilibili_subtitle import (
    bilibili_subtitle_unavailable_message,
    download_bilibili_audio,
    fetch_bilibili_subtitles_sync,
)
from douyin_parser import is_douyin_url
from subtitle_utils import (
    parse_bilibili_subtitle_json,
    parse_srt,
    parse_vtt,
    segments_to_plain_text,
)
from summarize_config import (
    DOWNLOAD_DIR,
    OPENAI_API_KEY,
    OPENAI_BASE_URL,
    WHISPER_MODEL,
    YTDLP_COOKIE_FILE,
    YTDLP_COOKIES_FROM_BROWSER,
)


def _normalize_url(url: str) -> str:
    u = url.strip()
    if "bilibili.com" in u and "www.bilibili.com" not in u:
        u = u.replace("://bilibili.com", "://www.bilibili.com")
        u = u.replace("://m.bilibili.com", "://www.bilibili.com")
    return u


def _ydl_subtitle_opts(outtmpl: str) -> dict[str, Any]:
    opts: dict[str, Any] = {
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": ["zh-Hans", "zh-Hant", "zh", "en"],
        "subtitlesformat": "vtt/best",
        "outtmpl": outtmpl,
        "quiet": True,
        "no_warnings": True,
        "ignoreerrors": True,
    }
    if YTDLP_COOKIE_FILE and os.path.isfile(YTDLP_COOKIE_FILE):
        opts["cookiefile"] = YTDLP_COOKIE_FILE
    elif YTDLP_COOKIES_FROM_BROWSER:
        opts["cookiesfrombrowser"] = (YTDLP_COOKIES_FROM_BROWSER,)
    return opts


def _ydl_audio_opts(outtmpl: str) -> dict[str, Any]:
    opts: dict[str, Any] = {
        "format": "bestaudio/best",
        "outtmpl": outtmpl,
        "quiet": True,
        "no_warnings": True,
        "postprocessors": [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "64"}
        ],
    }
    if YTDLP_COOKIE_FILE and os.path.isfile(YTDLP_COOKIE_FILE):
        opts["cookiefile"] = YTDLP_COOKIE_FILE
    elif YTDLP_COOKIES_FROM_BROWSER:
        opts["cookiesfrombrowser"] = (YTDLP_COOKIES_FROM_BROWSER,)
    return opts


def _parse_subtitle_file(path: str) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8", errors="ignore") as f:
        content = f.read()
    lower = path.lower()
    if lower.endswith(".json"):
        return parse_bilibili_subtitle_json(content)
    if lower.endswith(".srt"):
        return parse_srt(content)
    return parse_vtt(content)


def _extract_ytdlp_subtitles(url: str) -> tuple[list[dict[str, Any]], str]:
    url = _normalize_url(url)
    with tempfile.TemporaryDirectory() as tmp:
        outtmpl = os.path.join(tmp, "%(id)s.%(ext)s")
        opts = _ydl_subtitle_opts(outtmpl)
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.extract_info(url, download=True)
        except Exception:
            pass
        files = glob.glob(os.path.join(tmp, "*"))
        sub_files = [f for f in files if re.search(r"\.(vtt|srt|json)$", f, re.I)]
        if not sub_files:
            return [], "none"
        sub_files.sort(key=lambda p: (0 if "zh" in p.lower() else 1, p))
        segments = _parse_subtitle_file(sub_files[0])
        source = "auto_subtitle" if ".auto" in sub_files[0].lower() else "subtitle"
        return segments, source


def _transcribe_audio_file(path: str) -> list[dict[str, Any]]:
    if not OPENAI_API_KEY:
        raise ValueError(
            "无法获取字幕，且未配置 OPENAI_API_KEY 进行语音转写。"
            "请在 backend/.env 设置 OPENAI_API_KEY，或换有字幕的视频。"
        )
    with open(path, "rb") as audio_file:
        files = {"file": (os.path.basename(path), audio_file, "audio/mpeg")}
        data = {
            "model": WHISPER_MODEL,
            "response_format": "verbose_json",
            "timestamp_granularities[]": "segment",
        }
        headers = {"Authorization": f"Bearer {OPENAI_API_KEY}"}
        with httpx.Client(timeout=600) as client:
            resp = client.post(
                f"{OPENAI_BASE_URL}/audio/transcriptions",
                headers=headers,
                data=data,
                files=files,
            )
            resp.raise_for_status()
            result = resp.json()
    segments = []
    for seg in result.get("segments") or []:
        text = (seg.get("text") or "").strip()
        if text:
            segments.append({
                "start": float(seg.get("start") or 0),
                "end": float(seg.get("end") or 0),
                "text": text,
            })
    if not segments and result.get("text"):
        segments.append({"start": 0, "end": 0, "text": result["text"].strip()})
    return segments


def _download_bilibili_and_transcribe(url: str) -> tuple[list[dict[str, Any]], str]:
    audio_path = download_bilibili_audio(url, DOWNLOAD_DIR)
    try:
        segments = _transcribe_audio_file(audio_path)
        return segments, "asr"
    finally:
        try:
            if os.path.isfile(audio_path):
                os.remove(audio_path)
        except OSError:
            pass


def _download_ytdlp_audio_and_transcribe(url: str) -> tuple[list[dict[str, Any]], str]:
    url = _normalize_url(url)
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    outtmpl = os.path.join(DOWNLOAD_DIR, "asr_%(id)s.%(ext)s")
    opts = _ydl_audio_opts(outtmpl)
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        base = ydl.prepare_filename(info)
    audio_path = base
    if not os.path.isfile(audio_path):
        base_no_ext, _ = os.path.splitext(base)
        for ext in (".mp3", ".m4a", ".webm", ".opus", ".wav"):
            candidate = base_no_ext + ext
            if os.path.isfile(candidate):
                audio_path = candidate
                break
    if not os.path.isfile(audio_path):
        raise ValueError("无法提取音频用于语音转写")
    try:
        segments = _transcribe_audio_file(audio_path)
        return segments, "asr"
    finally:
        try:
            if os.path.isfile(audio_path):
                os.remove(audio_path)
        except OSError:
            pass


def extract_subtitles(url: str) -> dict[str, Any]:
    """
    提取视频字幕/转录。
    返回: segments, source, plain_text
    """
    url = _normalize_url(url)

    segments: list[dict[str, Any]] = []
    source = "none"

    if is_bilibili_url(url):
        # B 站：官方 API 取字幕，不走 yt-dlp（易触发 412）
        segments = fetch_bilibili_subtitles_sync(url)
        if segments:
            source = "subtitle"
        if not segments:
            segments, source = _download_bilibili_and_transcribe(url)
    else:
        if not is_douyin_url(url):
            try:
                segments, source = _extract_ytdlp_subtitles(url)
            except Exception:
                segments = []
        if not segments:
            segments, source = _download_ytdlp_audio_and_transcribe(url)

    if not segments:
        raise ValueError("无法获取该视频的字幕或转录文本，请换其他视频或配置 OPENAI_API_KEY")

    plain = segments_to_plain_text(segments)
    if len(plain.strip()) < 20:
        raise ValueError("转录文本过短，无法生成有效总结")

    return {
        "segments": segments,
        "source": source,
        "plain_text": plain,
        "char_count": len(plain),
    }
