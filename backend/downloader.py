import os
import re
from typing import Any

import yt_dlp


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


class VideoDownloader:
    """yt-dlp thin wrapper for parse / direct-url / download."""

    def __init__(self, download_dir: str | None = None, cookiefile: str | None = None):
        base = os.path.dirname(os.path.abspath(__file__))
        self.download_dir = download_dir or os.path.join(base, "downloads")
        os.makedirs(self.download_dir, exist_ok=True)
        self.cookiefile = cookiefile

    def _base_opts(self, download: bool = False) -> dict[str, Any]:
        opts: dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "user_agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
        }
        if download:
            opts.update({
                "outtmpl": os.path.join(self.download_dir, "%(title).200B [%(id)s].%(ext)s"),
                "merge_output_format": "mp4",
            })
        if self.cookiefile and os.path.isfile(self.cookiefile):
            opts["cookiefile"] = self.cookiefile
        return opts

    def _ensure_merged_format(self, format_id: str) -> str:
        """YouTube 等站点多为音视频分离流，需合并否则无声音。"""
        if not format_id or format_id in ("best", "bestvideo+bestaudio/best", "best/bestvideo+bestaudio"):
            return "bestvideo+bestaudio/best"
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

    def _normalize_formats(self, info: dict) -> list[dict]:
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
            label = f"{height}p {ext.upper()}" if height else f"{ext.upper()}"
            if not has_audio:
                label += " · 含音频"
            if size:
                label += f" ({_human_size(size)})"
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
        return result[:30]

    def parse_video(self, url: str) -> dict:
        opts = self._base_opts(download=False)
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)

        duration = info.get("duration") or 0
        mins, secs = divmod(int(duration), 60)
        hours, mins = divmod(mins, 60)
        if hours:
            duration_string = f"{hours}:{mins:02d}:{secs:02d}"
        else:
            duration_string = f"{mins}:{secs:02d}"

        return {
            "id": info.get("id") or "",
            "title": info.get("title") or "未知标题",
            "thumbnail": info.get("thumbnail") or "",
            "duration": duration,
            "duration_string": duration_string,
            "uploader": info.get("uploader") or info.get("channel") or "",
            "platform": _platform_name(url, info.get("extractor_key") or info.get("extractor")),
            "view_count": info.get("view_count"),
            "upload_date": info.get("upload_date") or "",
            "formats": self._normalize_formats(info),
            "subtitles": list((info.get("subtitles") or {}).keys())[:20],
        }

    def get_direct_url(self, url: str, format_id: str = "best") -> dict:
        if self._needs_server_merge(url):
            raise ValueError("该平台需服务端合并音视频，请使用服务端下载")
        opts = self._base_opts(download=False)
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
        opts = self._base_opts(download=True)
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
