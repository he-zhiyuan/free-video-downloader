"""AI 总结试用额度测试。"""
import os
import tempfile
import uuid

os.environ["JWT_SECRET"] = "test-secret"
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mktemp(suffix='.db')}"

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402
from api_auth import register_auth_routes  # noqa: E402
from api_summarize import register_summarize_routes  # noqa: E402

register_auth_routes(app)
register_summarize_routes(app)

client = TestClient(app)
device = "test-device-" + uuid.uuid4().hex


def test_guest_quota_and_trial():
    q = client.get("/api/auth/summary-quota", headers={"X-Device-Id": device})
    assert q.status_code == 200
    assert q.json()["quota"]["trial_remaining"] == 1

    # summarize will fail on subtitle but should not be 403 trial
    resp = client.post(
        "/api/summarize",
        headers={"X-Device-Id": device},
        json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "title": "t"},
    )
    assert resp.status_code != 403 or "TRIAL" not in resp.text

    q2 = client.get("/api/auth/summary-quota", headers={"X-Device-Id": device})
    assert q2.json()["quota"]["trial_remaining"] == 0
    print("guest_trial: OK")


def test_free_user_three_trials():
    email = f"trial_{uuid.uuid4().hex[:8]}@example.com"
    reg = client.post("/api/auth/register", json={"email": email, "password": "password123"})
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}", "X-Device-Id": device}

    q = client.get("/api/auth/summary-quota", headers=headers)
    assert q.json()["quota"]["trial_remaining"] == 3

    for i in range(3):
        client.post(
            "/api/summarize",
            headers=headers,
            json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "title": f"t{i}"},
        )

    q2 = client.get("/api/auth/summary-quota", headers=headers)
    assert q2.json()["quota"]["trial_remaining"] == 0

    blocked = client.post(
        "/api/summarize",
        headers=headers,
        json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "title": "block"},
    )
    assert blocked.status_code == 403
    assert blocked.json()["detail"]["error"] == "TRIAL_EXHAUSTED"
    print("free_user_trial: OK")


if __name__ == "__main__":
    test_guest_quota_and_trial()
    test_free_user_three_trials()
