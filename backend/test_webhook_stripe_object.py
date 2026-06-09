"""Webhook 对 StripeObject 的兼容性测试。"""
import os
import tempfile
import uuid
from datetime import datetime, timezone

os.environ["JWT_SECRET"] = "test-secret"
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mktemp(suffix='.db')}"

from database import SessionLocal, User, CheckoutOrder, init_db  # noqa: E402
from api_payment import _fulfill_checkout_session, _stripe_to_dict  # noqa: E402


class FakeStripeObject:
  """模拟 Stripe SDK 的 StripeObject（支持 [] 但不支持 .get）。"""

  def __init__(self, data):
    self._data = data

  def __getitem__(self, key):
    return self._data[key]

  def to_dict(self):
    return dict(self._data)


def test_fulfill_with_stripe_object():
    init_db()
    db = SessionLocal()
    user_id = str(uuid.uuid4())
    session_id = "cs_test_123"
    user = User(id=user_id, email="pro@example.com", password_hash="x")
    db.add(user)
    db.add(
        CheckoutOrder(
            user_id=user_id,
            stripe_session_id=session_id,
            status="pending",
        )
    )
    db.commit()

    session = FakeStripeObject(
        {
            "id": session_id,
            "payment_status": "paid",
            "client_reference_id": user_id,
            "metadata": FakeStripeObject({"user_id": user_id}),
            "amount_total": 999,
            "currency": "usd",
            "customer": "cus_test",
        }
    )

    assert _fulfill_checkout_session(db, session) is True
    db.commit()
    db.refresh(user)
    assert user.is_pro is True
    assert user.pro_purchased_at is not None
    assert _stripe_to_dict(session)["payment_status"] == "paid"
    print("webhook_stripe_object: OK")
    db.close()


if __name__ == "__main__":
    test_fulfill_with_stripe_object()
