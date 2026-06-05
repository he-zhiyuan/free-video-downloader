"""AI 视频总结模块配置（独立模块，不依赖 downloader）。"""
import os

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY") or ""
DEEPSEEK_BASE_URL = (os.getenv("DEEPSEEK_BASE_URL") or "https://api.deepseek.com").rstrip("/")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL") or "deepseek-chat"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY") or ""
OPENAI_BASE_URL = (os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
WHISPER_MODEL = os.getenv("WHISPER_MODEL") or "whisper-1"

SUMMARIZE_MAX_DURATION = int(os.getenv("SUMMARIZE_MAX_DURATION") or "7200")

YTDLP_COOKIE_FILE = os.getenv("YTDLP_COOKIE_FILE") or None
YTDLP_COOKIES_FROM_BROWSER = os.getenv("YTDLP_COOKIES_FROM_BROWSER") or None

DOWNLOAD_DIR = os.getenv("DOWNLOAD_DIR") or os.path.join(
    os.path.dirname(__file__), "downloads"
)
