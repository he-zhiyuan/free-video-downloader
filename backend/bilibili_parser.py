"""B 站解析：官方 Web API + try_look，访客无需配置 Cookie 即可 1080P。"""
import asyncio
import json
import re
from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx

_BILI_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
_BILI_HEADERS = {
    "User-Agent": _BILI_UA,
    "Referer": "https://www.bilibili.com/",
    "Origin": "https://www.bilibili.com",
}

# qn: 80=1080P, 64=720P, 32=480P, 16=360P（与 B 站 accept_quality 一致）
_QUALITY_PRESETS: list[tuple[int, int, str]] = [
    (1080, 80, "1080P 高清"),
    (720, 64, "720P 高清"),
    (480, 32, "480P 清晰"),
    (360, 16, "360P 流畅"),
]


def is_bilibili_url(url: str) -> bool:
    u = url.lower()
    return "bilibili.com" in u or "b23.tv" in u


def _run_async(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def qn_from_format_id(format_id: str) -> int:
    """将前端/yt-dlp 风格 format_id 映射为 B 站 qn。"""
    if format_id.startswith("bili-"):
        try:
            return int(format_id.split("-", 1)[1])
        except ValueError:
            pass
    m = re.search(r"height<=(\d+)", format_id or "")
    if m:
        h = int(m.group(1))
        for height, qn, _ in _QUALITY_PRESETS:
            if height == h:
                return qn
    return 80


async def _resolve_bvid(url: str) -> str:
    parsed = urlparse(url.strip())
    host = (parsed.netloc or "").lower()
    path = (parsed.path or "").strip("/")
    parts = path.split("/")

    if host == "b23.tv" and path:
        async with httpx.AsyncClient(follow_redirects=True, timeout=15) as client:
            resp = await client.get(url.strip(), headers=_BILI_HEADERS)
            return await _resolve_bvid(str(resp.url))

    if "bilibili.com" in host and len(parts) >= 2 and parts[0] == "video":
        bvid = parts[1]
        if bvid.startswith("BV"):
            return bvid
    raise ValueError("不是有效的 B 站视频链接")


def page_index_from_url(url: str) -> int:
    """解析 B 站分 P 参数 ?p=N（1 起），无效时默认第 1P。"""
    parsed = urlparse(url.strip())
    raw = (parse_qs(parsed.query).get("p") or ["1"])[0]
    try:
        return max(1, int(raw))
    except (TypeError, ValueError):
        return 1


def resolve_bilibili_page(view: dict[str, Any], url: str) -> dict[str, Any]:
    """按 URL 中的 ?p= 选取对应分 P；越界时回退到第 1P。"""
    pages = view.get("pages") or []
    if not pages:
        raise ValueError("无法获取视频分 P 信息")
    idx = page_index_from_url(url)
    if idx > len(pages):
        idx = 1
    return pages[idx - 1]


async def _fetch_view(bvid: str) -> dict[str, Any]:
    api = f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}"
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(api, headers=_BILI_HEADERS)
        resp.raise_for_status()
        body = resp.json()
    if body.get("code") != 0:
        raise ValueError(body.get("message") or "无法获取视频信息")
    data = body.get("data") or {}
    if not data.get("pages"):
        raise ValueError("无法获取视频分 P 信息")
    return data


async def _fetch_play_durl(bvid: str, cid: int, qn: int) -> dict[str, Any] | None:
    api = (
        "https://api.bilibili.com/x/player/playurl"
        f"?bvid={bvid}&cid={cid}&qn={qn}&fnval=0&fnver=0"
        f"&try_look=1&platform=html5&otype=json"
    )
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(api, headers=_BILI_HEADERS)
        resp.raise_for_status()
        body = resp.json()
    if body.get("code") != 0:
        return None
    durl = (body.get("data") or {}).get("durl") or []
    if not durl or not durl[0].get("url"):
        return None
    return durl[0]


def _format_duration(seconds: int) -> str:
    seconds = max(0, int(seconds))
    mins, secs = divmod(seconds, 60)
    hours, mins = divmod(mins, 60)
    if hours:
        return f"{hours}:{mins:02d}:{secs:02d}"
    return f"{mins}:{secs:02d}"


def _human_size(num: int | None) -> str:
    if not num:
        return ""
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024:
            return f"{num:.0f}{unit}" if unit == "B" else f"{num:.1f}{unit}"
        num /= 1024
    return f"{num:.1f}TB"


async def fetch_bilibili_info(url: str) -> dict[str, Any]:
    bvid = await _resolve_bvid(url)
    view = await _fetch_view(bvid)
    page = resolve_bilibili_page(view, url)
    cid = int(page["cid"])
    duration = int(page.get("duration") or view.get("duration") or 0)

    pic = (view.get("pic") or "").strip()
    if pic.startswith("//"):
        pic = "https:" + pic

    formats: list[dict[str, Any]] = []
    streams: dict[str, dict[str, Any]] = {}

    for height, qn, title in _QUALITY_PRESETS:
        part = await _fetch_play_durl(bvid, cid, qn)
        if not part:
            continue
        fid = f"bili-{qn}"
        size = int(part.get("size") or 0)
        label = title
        if size:
            label += f" ({_human_size(size)})"
        formats.append({
            "format_id": fid,
            "ext": "mp4",
            "resolution": f"{height}p",
            "height": height,
            "filesize": size or None,
            "filesize_approx": size or None,
            "label": label,
        })
        streams[fid] = {"url": part["url"], "size": size}

    if not formats:
        raise ValueError("无法获取播放地址，该视频可能需登录或仅支持 APP 观看")

    owner = view.get("owner") or {}
    return {
        "id": bvid,
        "cid": cid,
        "title": view.get("title") or "B站视频",
        "thumbnail": pic,
        "duration": duration,
        "duration_string": _format_duration(duration),
        "uploader": owner.get("name") or "",
        "formats": formats,
        "streams": streams,
    }


async def fetch_bilibili_stream(url: str, format_id: str) -> dict[str, Any]:
    """按 format_id 获取（或刷新）下载直链。"""
    qn = qn_from_format_id(format_id)
    bvid = await _resolve_bvid(url)
    view = await _fetch_view(bvid)
    page = resolve_bilibili_page(view, url)
    cid = int(page["cid"])
    part = await _fetch_play_durl(bvid, cid, qn)
    if not part:
        raise ValueError(f"无法获取该清晰度（qn={qn}），请换其他档位")
    return {"url": part["url"], "size": int(part.get("size") or 0), "title": view.get("title") or "video"}


def fetch_bilibili_info_sync(url: str) -> dict[str, Any]:
    return _run_async(fetch_bilibili_info(url))


def fetch_bilibili_stream_sync(url: str, format_id: str) -> dict[str, Any]:
    return _run_async(fetch_bilibili_stream(url, format_id))
