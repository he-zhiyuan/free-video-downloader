"""
应用入口：包含原有下载 API + AI 视频总结扩展。
不修改 main.py，通过本文件挂载 summarize 路由。
"""
import os

from dotenv import load_dotenv

load_dotenv()

from main import app  # noqa: E402
from api_auth import register_auth_routes  # noqa: E402
from api_payment import register_payment_routes  # noqa: E402
from api_summarize import register_summarize_routes  # noqa: E402

register_auth_routes(app)
register_payment_routes(app)
register_summarize_routes(app)

if __name__ == "__main__":
    import uvicorn

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host=host, port=port)
