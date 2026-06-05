import os
import re
from typing import Any

import httpx
import yt_dlp

from bilibili_parser import (
    fetch_bilibili_info_sync,
    fetch_bilibili_stream_sync,
    is_bilibili_url,
)
from douyin_parser import fetch_douyin_info_sync, is_douyin_url

_BILIBILI_REFERER = "https://www.bilibili.com/"


def _format_duration(seconds: int) -> tuple[int, str]:
    seconds = max(0, int(seconds))
    mins, secs = divmod(seconds, 60)
    hours, mins = divmod(mins, 60)
    if hours:
        return seconds, f"{hours}:{mins:02d}:{secs:02d}"
    return seconds, f"{mins}:{secs:02d}"


def _human_size(num: int | None) -> str:
    if not num:
        return ""
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024:
            return f"{num:.0f}{unit}" if unit == "B" else f"{num:.1f}{unit}"
        num /= 1024
    return f"{num:.1f}TB"


def _platform_name(url: str, extractor: str | None) -> str:
    if "youtube" in url or (extractor or "").startswith("youtube"):
        return "YouTube"
    if "bilibili" in url or (extractor or "") == "BiliBili":
        return "Bilibili"
    if "douyin" in url or (extractor or "") == "Douyin":
        return "Douyin"
    if "tiktok" in url:
        return "TikTok"
    return extractor or "Unknown"


def normalize_url(url: str) -> str:
    """统一 B 站等链接格式，减少解析失败。"""
    u = url.strip()
    if "bilibili.com" in u and "www.bilibili.com" not in u:
        u = u.replace("://bilibili.com", "://www.bilibili.com")
        u = u.replace("://m.bilibili.com", "://www.bilibili.com")
    return u


def strip_ansi(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


def format_user_error(exc: Exception, url: str) -> str:
    msg = strip_ansi(str(exc))
    if "cookie database" in msg.lower():
        return (
            "无法读取浏览器 Cookie（请关闭该浏览器后重试，或改用 edge / firefox，"
            "或导出 cookies.txt 设置 YTDLP_COOKIE_FILE）。"
        )
    if "412" in msg and "bilibili" in url.lower():
        return (
            "B站反爬拦截(HTTP 412)。请执行 pip install -U yt-dlp 并重启后端；"
            "若仍失败，在 backend/.env 设置 YTDLP_COOKIES_FROM_BROWSER=edge，"
            "并先在浏览器打开 bilibili.com（Chrome 需关闭后再读 Cookie）。"
        )
    if "bilibili" in url.lower() and ("401" in msg or "352" in msg or "login" in msg.lower()):
        return "B站需要登录态，请配置浏览器 Cookie 后重试（见 .env.example）。"
    if is_douyin_url(url):
        return f"抖音解析失败：{msg}"
    return msg


class VideoDownloader:
    """yt-dlp thin wrapper for parse / direct-url / download."""

    def __init__(
        self,
        download_dir: str | None = None,
        cookiefile: str | None = None,
        cookies_from_browser: str | None = None,
    ):
        base = os.path.dirname(os.path.abspath(__file__))
        self.download_dir = download_dir or os.path.join(base, "downloads")
        os.makedirs(self.download_dir, exist_ok=True)
        self.cookiefile = cookiefile
        self.cookies_from_browser = cookies_from_browser

    def _is_bilibili(self, url: str) -> bool:
        return is_bilibili_url(url)

    def _is_douyin(self, url: str) -> bool:
        return is_douyin_url(url)

    def _parse_douyin(self, url: str) -> dict:
        raw = fetch_douyin_info_sync(url)
        duration, duration_string = _format_duration(raw.get("duration") or 0)
        height = int(raw.get("height") or 0)
        filesize = raw.get("filesize")
        return {
            "id": raw["id"],
            "title": raw["title"],
            "thumbnail": raw["thumbnail"],
            "duration": duration,
            "duration_string": duration_string if duration > 0 else "",
            "uploader": raw["uploader"],
            "platform": "Douyin",
            "view_count": None,
            "upload_date": "",
            "formats": [
                {
                    "format_id": "best",
                    "ext": "mp4",
                    "resolution": f"{height}p" if height else "default",
                    "height": height,
                    "filesize": filesize,
                    "filesize_approx": filesize,
                    "label": self._make_format_label(
                        height,
                        "mp4",
                        size=filesize,
                        title="默认画质（无水印）" if not height else None,
                    ),
                }
            ],
            "subtitles": [],
            "quality_note": None,
        }

    def _download_remote_mp4(
        self, video_url: str, title: str, *, referer: str, default_name: str = "video"
    ) -> dict:
        safe = re.sub(r'[\\/:*?"<>|]', "_", title)[:100] or default_name
        filepath = os.path.join(self.download_dir, f"{safe}.mp4")
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Referer": referer,
        }
        with httpx.Client(timeout=httpx.Timeout(30.0, read=1800.0), follow_redirects=True) as client:
            with client.stream("GET", video_url, headers=headers) as resp:
                resp.raise_for_status()
                with open(filepath, "wb") as f:
                    for chunk in resp.iter_bytes(chunk_size=1024 * 256):
                        f.write(chunk)
        return {"filepath": filepath, "filename": f"{safe}.mp4"}

    def _download_douyin_file(self, video_url: str, title: str) -> dict:
        return self._download_remote_mp4(
            video_url, title, referer="https://www.douyin.com/", default_name="douyin_video"
        )

    def _parse_bilibili(self, url: str) -> dict:
        raw = fetch_bilibili_info_sync(url)
        return {
            "id": raw["id"],
            "title": raw["title"],
            "thumbnail": raw["thumbnail"],
            "duration": raw["duration"],
            "duration_string": raw["duration_string"],
            "uploader": raw["uploader"],
            "platform": "Bilibili",
            "view_count": None,
            "upload_date": "",
            "formats": raw["formats"],
            "subtitles": [],
            "quality_note": None,
        }

    def _download_bilibili_file(self, url: str, format_id: str) -> dict:
        stream = fetch_bilibili_stream_sync(url, format_id)
        return self._download_remote_mp4(
            stream["url"],
            stream["title"],
            referer=_BILIBILI_REFERER,
            default_name="bilibili_video",
        )

    def _base_opts(self, download: bool = False, url: str | None = None) -> dict[str, Any]:
        opts: dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "user_agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
        }
        if url and self._is_bilibili(url):
            opts["http_headers"] = {
                "Referer": _BILIBILI_REFERER,
                "Origin": "https://www.bilibili.com",
            }
        if download:
            opts.update({
                "outtmpl": os.path.join(self.download_dir, "%(title).200B [%(id)s].%(ext)s"),
                "merge_output_format": "mp4",
                "concurrent_fragment_downloads": 4,
                "retries": 3,
            })
        if self.cookiefile and os.path.isfile(self.cookiefile):
            opts["cookiefile"] = self.cookiefile
        elif self.cookies_from_browser:
            browser = self.cookies_from_browser.strip().lower()
            opts["cookiesfrombrowser"] = (browser,)
        return opts

    def _has_auth_cookies(self) -> bool:
        if self.cookiefile and os.path.isfile(self.cookiefile):
            return True
        return bool(self.cookies_from_browser)

    def _estimate_size_at_height(self, formats: list[dict], height: int) -> int | None:
        """B 站音视频分离：估算某清晰度「视频轨 + 音频轨」合计大小。"""
        best_video = None
        best_audio = None
        for f in formats:
            vcodec = f.get("vcodec")
            acodec = f.get("acodec")
            h = int(f.get("height") or 0)
            if vcodec and vcodec != "none" and h == height:
                if not best_video or (f.get("tbr") or 0) > (best_video.get("tbr") or 0):
                    best_video = f
            if acodec and acodec != "none" and (not vcodec or vcodec == "none"):
                rate = f.get("abr") or f.get("tbr") or 0
                if not best_audio or rate > (best_audio.get("abr") or best_audio.get("tbr") or 0):
                    best_audio = f
        total = 0
        found = False
        for part in (best_video, best_audio):
            if not part:
                continue
            size = part.get("filesize") or part.get("filesize_approx")
            if size:
                total += int(size)
                found = True
        return total if found else None

    def _make_format_label(
        self,
        height: int,
        ext: str,
        *,
        has_audio_note: bool = False,
        size: int | None = None,
        title: str | None = None,
    ) -> str:
        if title:
            base = title
        elif height:
            base = f"{height}p {ext.upper()}"
        else:
            base = ext.upper()
        if has_audio_note:
            base += " · 含音频"
        if size:
            base += f" ({_human_size(size)})"
        return base

    def _bilibili_quality_presets(self, formats: list[dict]) -> list[dict]:
        """B 站高清流需登录 Cookie；用 format 筛选器在下载时选取最高可用画质。"""
        presets = [
            (1080, "bestvideo[height<=1080]+bestaudio/best", "1080P 高清"),
            (720, "bestvideo[height<=720]+bestaudio/best", "720P 高清"),
            (480, "bestvideo[height<=480]+bestaudio/best", "480P 标清"),
            (360, "bestvideo[height<=360]+bestaudio/best", "360P 流畅"),
        ]
        items = []
        for h, fid, title in presets:
            size = self._estimate_size_at_height(formats, h)
            items.append({
                "format_id": fid,
                "ext": "mp4",
                "resolution": f"{h}p",
                "height": h,
                "filesize": size,
                "filesize_approx": size,
                "vcodec": "avc1",
                "acodec": "aac",
                "label": self._make_format_label(
                    h, "mp4", has_audio_note=True, size=size, title=title
                ),
            })
        return items

    def _ensure_merged_format(self, format_id: str) -> str:
        """YouTube 等站点多为音视频分离流，需合并否则无声音。"""
        if not format_id or format_id in ("best", "bestvideo+bestaudio/best", "best/bestvideo+bestaudio"):
            return "bestvideo+bestaudio/best"
        if "bestvideo[" in format_id or format_id.startswith("bestvideo+"):
            return format_id
        if "+bestaudio" in format_id or format_id.endswith("/best"):
            return format_id
        if format_id.isdigit():
            return f"{format_id}+bestaudio/best"
        base = format_id.split("+")[0]
        if base.isdigit():
            return f"{format_id}+bestaudio/best"
        return format_id

    def _needs_server_merge(self, url: str) -> bool:
        u = url.lower()
        return any(
            x in u
            for x in ("youtube.com", "youtu.be", "bilibili.com", "tiktok.com", "douyin.com")
        )

    def _normalize_formats(self, info: dict, url: str | None = None) -> list[dict]:
        formats = info.get("formats") or []
        by_height: dict[int, dict] = {}

        for f in formats:
            if not f.get("vcodec") or f.get("vcodec") == "none":
                continue
            height = int(f.get("height") or 0)
            prev = by_height.get(height)
            if not prev or (f.get("tbr") or 0) > (prev.get("tbr") or 0):
                by_height[height] = f

        result: list[dict] = []
        seen_ids: set[str] = set()

        for height in sorted(by_height.keys(), reverse=True):
            f = by_height[height]
            fid = f.get("format_id")
            if not fid:
                continue
            has_audio = f.get("acodec") and f.get("acodec") != "none"
            download_id = fid if has_audio else f"{fid}+bestaudio"
            if download_id in seen_ids:
                continue
            seen_ids.add(download_id)
            ext = f.get("ext") or "mp4"
            resolution = f.get("resolution") or (f"{f.get('width')}x{height}" if height else "unknown")
            size = f.get("filesize") or f.get("filesize_approx")
            label = self._make_format_label(
                height, ext, has_audio_note=not has_audio, size=size
            )
            result.append({
                "format_id": download_id,
                "ext": ext,
                "resolution": resolution,
                "height": height,
                "filesize": f.get("filesize"),
                "filesize_approx": f.get("filesize_approx"),
                "vcodec": f.get("vcodec"),
                "acodec": f.get("acodec"),
                "label": label,
            })

        result.sort(key=lambda x: x.get("height") or 0, reverse=True)
        if not result and info.get("url"):
            result.append({
                "format_id": "best",
                "ext": info.get("ext") or "mp4",
                "resolution": "default",
                "height": info.get("height") or 0,
                "filesize": info.get("filesize"),
                "filesize_approx": info.get("filesize_approx"),
                "label": "默认画质",
            })

        if url and self._is_bilibili(url):
            merged: dict[int, dict] = {
                p["height"]: p for p in self._bilibili_quality_presets(formats)
            }
            for item in result:
                h = int(item.get("height") or 0)
                if h and h not in merged:
                    merged[h] = item
            result = sorted(merged.values(), key=lambda x: x.get("height") or 0, reverse=True)

        return result[:30]

    def parse_video(self, url: str) -> dict:
        url = normalize_url(url)
        if self._is_douyin(url):
            return self._parse_douyin(url)
        if self._is_bilibili(url):
            return self._parse_bilibili(url)
        opts = self._base_opts(download=False, url=url)
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)

        duration = info.get("duration") or 0
        mins, secs = divmod(int(duration), 60)
        hours, mins = divmod(mins, 60)
        if hours:
            duration_string = f"{hours}:{mins:02d}:{secs:02d}"
        else:
            duration_string = f"{mins}:{secs:02d}"

        platform = _platform_name(url, info.get("extractor_key") or info.get("extractor"))
        normalized = self._normalize_formats(info, url)
        quality_note = None

        return {
            "id": info.get("id") or "",
            "title": info.get("title") or "未知标题",
            "thumbnail": info.get("thumbnail") or "",
            "duration": duration,
            "duration_string": duration_string,
            "uploader": info.get("uploader") or info.get("channel") or "",
            "platform": platform,
            "view_count": info.get("view_count"),
            "upload_date": info.get("upload_date") or "",
            "formats": normalized,
            "subtitles": list((info.get("subtitles") or {}).keys())[:20],
            "quality_note": quality_note,
        }

    def get_direct_url(self, url: str, format_id: str = "best") -> dict:
        url = normalize_url(url)
        if self._is_douyin(url):
            raw = fetch_douyin_info_sync(url)
            return {
                "direct_url": raw["video_url"],
                "ext": "mp4",
                "filesize": None,
            }
        if self._is_bilibili(url):
            stream = fetch_bilibili_stream_sync(url, format_id)
            return {
                "direct_url": stream["url"],
                "ext": "mp4",
                "filesize": stream.get("size"),
            }
        if self._needs_server_merge(url):
            raise ValueError("该平台需服务端合并音视频，请使用服务端下载")
        opts = self._base_opts(download=False, url=url)
        opts["format"] = self._ensure_merged_format(format_id)
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
        # 分离流无法作为单一可下载直链
        if info.get("requested_formats") and len(info["requested_formats"]) > 1:
            raise ValueError("需合并音视频，请使用服务端下载")
        direct = info.get("url")
        if not direct and info.get("requested_formats"):
            direct = info["requested_formats"][0].get("url")
        if not direct:
            raise ValueError("无法获取直链，请使用服务端下载")
        return {
            "direct_url": direct,
            "ext": info.get("ext") or "mp4",
            "filesize": info.get("filesize") or info.get("filesize_approx"),
        }

    def download_video(self, url: str, format_id: str = "bestvideo+bestaudio/best") -> dict:
        url = normalize_url(url)
        if self._is_douyin(url):
            raw = fetch_douyin_info_sync(url)
            return self._download_douyin_file(raw["video_url"], raw["title"])
        if self._is_bilibili(url):
            return self._download_bilibili_file(url, format_id)
        opts = self._base_opts(download=True, url=url)
        opts["format"] = self._ensure_merged_format(format_id)
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filepath = ydl.prepare_filename(info)
        if not os.path.isfile(filepath):
            base, _ = os.path.splitext(filepath)
            for ext in (".mp4", ".webm", ".mkv", ".flv"):
                if os.path.isfile(base + ext):
                    filepath = base + ext
                    break
        title = info.get("title") or "video"
        safe = re.sub(r'[\\/:*?"<>|]', "_", title)[:100]
        ext = os.path.splitext(filepath)[1] or ".mp4"
        return {
            "filepath": filepath,
            "filename": f"{safe}{ext}",
        }
