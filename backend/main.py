import asyncio
import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv

load_dotenv()

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from downloader import VideoDownloader, format_user_error, normalize_url

DOWNLOAD_DIR = os.getenv("DOWNLOAD_DIR") or os.path.join(
    os.path.dirname(__file__), "downloads"
)
COOKIE_FILE = os.getenv("YTDLP_COOKIE_FILE") or None
COOKIES_FROM_BROWSER = os.getenv("YTDLP_COOKIES_FROM_BROWSER") or None
CORS_ORIGINS = [
    o.strip()
    for o in (os.getenv("CORS_ORIGINS") or "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if o.strip()
]

downloader = VideoDownloader(
    download_dir=DOWNLOAD_DIR,
    cookiefile=COOKIE_FILE,
    cookies_from_browser=COOKIES_FROM_BROWSER,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    yield
    if os.path.isdir(DOWNLOAD_DIR):
        for name in os.listdir(DOWNLOAD_DIR):
            path = os.path.join(DOWNLOAD_DIR, name)
            try:
                if os.path.isfile(path):
                    os.remove(path)
            except OSError:
                pass


app = FastAPI(
    title="万能视频下载器 API",
    description="基于 yt-dlp 的视频解析与下载服务",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ParseRequest(BaseModel):
    url: str


class DownloadRequest(BaseModel):
    url: str
    format_id: str = "bestvideo+bestaudio/best"


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "message": "万能视频下载器服务运行中"}


@app.post("/api/parse")
async def parse_video(req: ParseRequest):
    url = normalize_url(req.url)
    try:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, downloader.parse_video, url)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail={"success": False, "error": format_user_error(e, url)},
        )


@app.post("/api/direct-url")
async def get_direct_url(req: DownloadRequest):
    url = normalize_url(req.url)
    try:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None, downloader.get_direct_url, url, req.format_id
        )
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail={"success": False, "error": format_user_error(e, url)},
        )


@app.post("/api/download")
async def download_video(req: DownloadRequest):
    url = normalize_url(req.url)
    try:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            downloader.download_video,
            url,
            req.format_id,
        )
        filepath = result["filepath"]
        if not os.path.isfile(filepath):
            raise HTTPException(status_code=500, detail="下载的文件不存在")
        return FileResponse(
            path=filepath,
            filename=result["filename"],
            media_type="application/octet-stream",
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail={"success": False, "error": format_user_error(e, url)},
        )


def _thumbnail_fetch_headers(image_url: str) -> dict[str, str]:
    lower = image_url.lower()
    ua = (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1"
    )
    if "douyinpic.com" in lower or "douyin.com" in lower or "iesdouyin.com" in lower:
        return {"User-Agent": ua, "Referer": "https://www.douyin.com/"}
    if "bilibili" in lower or "hdslb.com" in lower:
        return {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://www.bilibili.com/",
        }
    return {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": image_url,
    }


@app.get("/api/proxy/thumbnail")
async def proxy_thumbnail(url: str = Query(..., description="缩略图 URL")):
    image_url = url.strip()
    if not image_url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="无效的图片地址")
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
            resp = await client.get(image_url, headers=_thumbnail_fetch_headers(image_url))
            resp.raise_for_status()
            content_type = resp.headers.get("content-type") or "image/jpeg"
            if "webp" in image_url.lower() and "image/" not in content_type:
                content_type = "image/webp"
            return StreamingResponse(
                iter([resp.content]),
                media_type=content_type,
                headers={"Cache-Control": "public, max-age=86400"},
            )
    except Exception:
        raise HTTPException(status_code=502, detail="缩略图加载失败")


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host=host, port=port)
