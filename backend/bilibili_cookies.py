"""B 站 Cookie 加载（Netscape cookies.txt）。"""
import os
from http.cookiejar import MozillaCookieJar
from typing import Any

import httpx

from summarize_config import YTDLP_COOKIE_FILE

_BILI_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Referer": "https://www.bilibili.com/",
}


def _cookie_file_candidates() -> list[str]:
    base = os.path.dirname(__file__)
    paths: list[str] = []
    if YTDLP_COOKIE_FILE:
        paths.append(YTDLP_COOKIE_FILE)
        if not os.path.isabs(YTDLP_COOKIE_FILE):
            paths.append(os.path.join(base, YTDLP_COOKIE_FILE))
    paths.append(os.path.join(base, "www.bilibili.com_cookies.txt"))
    paths.append(os.path.join(base, "cookies.txt"))
    seen: set[str] = set()
    result: list[str] = []
    for p in paths:
        ap = os.path.abspath(p)
        if ap not in seen:
            seen.add(ap)
            result.append(ap)
    return result


def load_bilibili_cookies() -> dict[str, str]:
    """加载 B 站 Cookie；AI 字幕接口通常需要登录态（含 SESSDATA）。"""
    for path in _cookie_file_candidates():
        if not os.path.isfile(path):
            continue
        try:
            jar = MozillaCookieJar(path)
            jar.load(ignore_discard=True, ignore_expires=True)
            cookies = {c.name: c.value for c in jar if c.value}
            if cookies:
                return cookies
        except Exception:
            continue
    return {}


def is_bilibili_logged_in() -> bool:
    """通过 nav 接口检测 Cookie 是否仍有效（SESSDATA 存在但可能已过期）。"""
    cookies = load_bilibili_cookies()
    if not cookies.get("SESSDATA"):
        return False
    try:
        with httpx.Client(timeout=10, cookies=cookies) as client:
            resp = client.get("https://api.bilibili.com/x/web-interface/nav", headers=_BILI_HEADERS)
            body = resp.json()
        return bool((body.get("data") or {}).get("isLogin"))
    except Exception:
        return False


def bilibili_cookie_hint() -> str:
    path = _cookie_file_candidates()[0] if _cookie_file_candidates() else "cookies.txt"
    return (
        "B 站 AI 字幕通常需要登录 Cookie。"
        f"请将浏览器登录 bilibili.com 后的 cookies 导出为 Netscape 格式，"
        f"保存为 backend/cookies.txt，或在 .env 设置 YTDLP_COOKIE_FILE=./cookies.txt 后重启服务。"
        f"（需包含 SESSDATA；若已配置仍失败，请重新导出——Cookie 会过期）"
    )


def bilibili_cookie_expired_hint() -> str:
    return (
        "B 站 Cookie 已失效或未登录（SESSDATA 过期）。"
        "请重新在浏览器登录 bilibili.com，导出最新 cookies.txt 到 backend/ 并重启服务。"
    )
