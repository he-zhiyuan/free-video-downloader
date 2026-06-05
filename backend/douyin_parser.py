"""抖音解析：基于 parse-video-py（iesdouyin 分享页），访客无需提供 Cookie。"""
import asyncio
import json
import re
from typing import Any

import httpx
from parse_video_py import parse_video_share_url

_MOBILE_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1"
)
_DOUYIN_HEADERS = {
    "User-Agent": _MOBILE_UA,
    "Referer": "https://www.douyin.com/",
}


def is_douyin_url(url: str) -> bool:
    u = url.lower()
    return "douyin.com" in u or "iesdouyin.com" in u


def _run_async(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def _extract_video_id(url: str) -> str:
    for pat in (r"/video/(\d+)", r"/note/(\d+)", r"modal_id=(\d+)"):
        m = re.search(pat, url)
        if m:
            return m.group(1)
    return ""


def _find_item_list(obj: Any, depth: int = 0) -> list | None:
    if depth > 12:
        return None
    if isinstance(obj, dict):
        if "item_list" in obj and isinstance(obj["item_list"], list):
            return obj["item_list"]
        for v in obj.values():
            found = _find_item_list(v, depth + 1)
            if found:
                return found
    elif isinstance(obj, list):
        for item in obj:
            found = _find_item_list(item, depth + 1)
            if found:
                return found
    return None


def _duration_seconds_from_video_field(raw: int | float | None) -> int:
    """抖音 video.duration 一般为毫秒。"""
    if not raw:
        return 0
    val = int(raw)
    if val > 1000:
        return val // 1000
    return val


def _pick_cover_url(item: dict) -> str:
    """优先 JPEG/PNG 封面，避免 .webp?xxx 被误判为可用。"""
    video = item.get("video") or {}
    url_list = (video.get("cover") or {}).get("url_list") or []
    if not url_list:
        return ""

    def path_of(u: str) -> str:
        return u.split("?")[0].lower()

    for u in url_list:
        p = path_of(u)
        if p.endswith((".jpeg", ".jpg", ".png")):
            return u
    for u in url_list:
        if not path_of(u).endswith(".webp"):
            return u
    return url_list[0]


def _pick_filesize_from_item(item: dict) -> int | None:
    video = item.get("video") or {}
    play_addr = video.get("play_addr") or {}
    if play_addr.get("data_size"):
        return int(play_addr["data_size"])
    best = None
    for br in video.get("bit_rate") or []:
        size = (br.get("play_addr") or {}).get("data_size")
        if size:
            size = int(size)
            if not best or size > best:
                best = size
    return best


async def _resolve_video_id(url: str) -> str:
    vid = _extract_video_id(url)
    if vid:
        return vid
    async with httpx.AsyncClient(follow_redirects=True, timeout=15) as client:
        resp = await client.get(url, headers=_DOUYIN_HEADERS)
        return _extract_video_id(str(resp.url))


async def _fetch_aweme_meta(video_id: str) -> dict[str, Any]:
    share_url = f"https://www.iesdouyin.com/share/video/{video_id}/"
    async with httpx.AsyncClient(follow_redirects=True, timeout=15) as client:
        resp = await client.get(share_url, headers=_DOUYIN_HEADERS)
        resp.raise_for_status()
    match = re.search(
        r"window\._ROUTER_DATA\s*=\s*(\{.+?\})\s*</script>",
        resp.text,
        re.DOTALL,
    )
    if not match:
        return {}
    data = json.loads(match.group(1))
    items = _find_item_list(data)
    if not items:
        return {}
    item = items[0]
    video = item.get("video") or {}
    return {
        "duration": _duration_seconds_from_video_field(video.get("duration")),
        "height": int(video.get("height") or 0),
        "filesize": _pick_filesize_from_item(item),
        "cover_url": _pick_cover_url(item),
    }


async def _probe_video_filesize(video_url: str) -> int | None:
    async with httpx.AsyncClient(follow_redirects=True, timeout=20) as client:
        resp = await client.head(video_url, headers=_DOUYIN_HEADERS)
        if resp.status_code >= 400:
            resp = await client.get(
                video_url,
                headers={**_DOUYIN_HEADERS, "Range": "bytes=0-0"},
            )
        cl = resp.headers.get("content-length")
        if cl and cl.isdigit():
            return int(cl)
    return None


async def fetch_douyin_info(url: str) -> dict[str, Any]:
    info = await parse_video_share_url(url)
    video_url = (info.video_url or "").strip()
    if not video_url and info.images:
        raise ValueError("该链接为抖音图集，当前仅支持视频下载")
    if not video_url:
        raise ValueError("未能解析到抖音视频地址，请确认链接有效")

    video_id = await _resolve_video_id(url)
    meta: dict[str, Any] = {}
    if video_id:
        try:
            meta = await _fetch_aweme_meta(video_id)
        except (httpx.HTTPError, json.JSONDecodeError, ValueError, KeyError):
            meta = {}

    filesize = meta.get("filesize")
    if not filesize:
        try:
            filesize = await _probe_video_filesize(video_url)
        except httpx.HTTPError:
            filesize = None

    author = info.author
    cover = (meta.get("cover_url") or info.cover_url or "").strip()
    return {
        "id": video_id or "douyin",
        "title": info.title or "抖音视频",
        "thumbnail": cover,
        "video_url": video_url,
        "uploader": (author.name if author else "") or "",
        "music_url": info.music_url or "",
        "duration": int(meta.get("duration") or 0),
        "height": int(meta.get("height") or 0),
        "filesize": filesize,
    }


def fetch_douyin_info_sync(url: str) -> dict[str, Any]:
    return _run_async(fetch_douyin_info(url))
