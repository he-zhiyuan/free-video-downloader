"""会员与支付模块冒烟测试（无需 Stripe 密钥）。"""
import os
import tempfile

os.environ["JWT_SECRET"] = "test-secret-key"
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mktemp(suffix='.db')}"

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402
from api_auth import register_auth_routes  # noqa: E402
from api_payment import register_payment_routes  # noqa: E402

register_auth_routes(app)
register_payment_routes(app)

client = TestClient(app)


def test_auth_flow():
    reg = client.post("/api/auth/register", json={"email": "test@example.com", "password": "password123"})
    assert reg.status_code == 200, reg.text
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["user"]["is_pro"] is False

    login = client.post("/api/auth/login", json={"email": "test@example.com", "password": "password123"})
    assert login.status_code == 200

    checkout = client.post("/api/payment/checkout", headers=headers)
    assert checkout.status_code == 503  # Stripe 未配置

    print("auth_flow: OK")


if __name__ == "__main__":
    test_auth_flow()
