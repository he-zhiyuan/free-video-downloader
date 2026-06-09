"""Pro 门禁冒烟测试。"""
import os
import tempfile

os.environ["JWT_SECRET"] = "test-secret-key"
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mktemp(suffix='.db')}"

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402
from api_auth import register_auth_routes  # noqa: E402
from api_summarize import register_summarize_routes  # noqa: E402

register_auth_routes(app)
register_summarize_routes(app)

client = TestClient(app)

reg = client.post("/api/auth/register", json={"email": "free@example.com", "password": "password123"})
token = reg.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

resp = client.post(
    "/api/summarize",
    headers=headers,
    json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "title": "test"},
)
assert resp.status_code == 403, resp.text
body = resp.json()
assert body["detail"]["error"] == "PRO_REQUIRED"
print("pro_gate: OK")
