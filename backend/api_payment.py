"""Stripe 一次性买断 Pro 支付 API。"""
import logging
import os
import uuid
from datetime import datetime, timezone

import stripe
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from auth_utils import get_current_user, user_to_dict
from database import CheckoutOrder, StripeEvent, User, get_db

STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY") or ""
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET") or ""
STRIPE_PRICE_ID = os.getenv("STRIPE_PRICE_ID") or ""
STRIPE_SUCCESS_URL = os.getenv("STRIPE_SUCCESS_URL") or "http://localhost:5173/?payment=success"
STRIPE_CANCEL_URL = os.getenv("STRIPE_CANCEL_URL") or "http://localhost:5173/?payment=cancel"

if STRIPE_SECRET_KEY:
    stripe.api_key = STRIPE_SECRET_KEY

router = APIRouter(prefix="/api/payment", tags=["payment"])
logger = logging.getLogger(__name__)


def _stripe_to_dict(obj) -> dict:
    """Stripe SDK 返回 StripeObject（含嵌套 metadata），需递归转为普通 dict。"""
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return {k: _stripe_value(v) for k, v in obj.items()}
    to_dict = getattr(obj, "to_dict", None)
    if callable(to_dict):
        return _stripe_to_dict(to_dict())
    try:
        return {k: _stripe_value(v) for k, v in dict(obj).items()}
    except TypeError:
        return {}


def _stripe_value(val):
    if val is None:
        return None
    if isinstance(val, (str, int, float, bool)):
        return val
    if isinstance(val, list):
        return [_stripe_value(item) for item in val]
    if isinstance(val, dict):
        return {k: _stripe_value(v) for k, v in val.items()}
    to_dict = getattr(val, "to_dict", None)
    if callable(to_dict):
        return _stripe_to_dict(to_dict())
    try:
        return {k: _stripe_value(v) for k, v in dict(val).items()}
    except TypeError:
        return val


def _ensure_stripe_configured():
    if not STRIPE_SECRET_KEY or not STRIPE_PRICE_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "success": False,
                "error": "STRIPE_NOT_CONFIGURED",
                "message": "支付功能尚未配置，请联系管理员",
            },
        )


@router.post("/checkout")
def create_checkout_session(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _ensure_stripe_configured()
    if user.is_pro:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"success": False, "error": "ALREADY_PRO", "message": "您已是 Pro 会员"},
        )

    pending = (
        db.query(CheckoutOrder)
        .filter(CheckoutOrder.user_id == user.id, CheckoutOrder.status == "pending")
        .order_by(CheckoutOrder.created_at.desc())
        .first()
    )
    if pending:
        try:
            existing = stripe.checkout.Session.retrieve(pending.stripe_session_id)
            if existing.status == "open" and existing.url:
                return {"success": True, "checkout_url": existing.url, "session_id": existing.id}
            if existing.status == "complete" and existing.payment_status == "paid":
                pending.status = "paid"
                db.commit()
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"success": False, "error": "ALREADY_PRO", "message": "您已是 Pro 会员"},
                )
            pending.status = "expired"
            db.commit()
        except stripe.error.StripeError:
            pending.status = "expired"
            db.commit()

    attempt_id = uuid.uuid4().hex[:12]
    try:
        session = stripe.checkout.Session.create(
            mode="payment",
            line_items=[{"price": STRIPE_PRICE_ID, "quantity": 1}],
            success_url=STRIPE_SUCCESS_URL,
            cancel_url=STRIPE_CANCEL_URL,
            client_reference_id=user.id,
            metadata={"user_id": user.id},
            customer_email=user.email,
            idempotency_key=f"checkout-{user.id}-{attempt_id}",
        )
    except stripe.error.StripeError as exc:
        msg = str(exc.user_message or exc)
        logger.error("Stripe Checkout 创建失败: %s", msg)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"success": False, "error": "STRIPE_ERROR", "message": msg},
        ) from exc

    order = CheckoutOrder(
        user_id=user.id,
        stripe_session_id=session.id,
        status="pending",
        amount=session.amount_total,
        currency=session.currency,
    )
    db.add(order)
    db.commit()

    if not session.url:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"success": False, "error": "STRIPE_ERROR", "message": "无法创建支付页面"},
        )
    return {"success": True, "checkout_url": session.url, "session_id": session.id}


@router.get("/status")
def payment_status(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if _sync_user_pending_checkout(db, user):
        db.commit()
        db.refresh(user)

    latest_order = (
        db.query(CheckoutOrder)
        .filter(CheckoutOrder.user_id == user.id)
        .order_by(CheckoutOrder.created_at.desc())
        .first()
    )
    return {
        "success": True,
        "is_pro": user.is_pro,
        "user": user_to_dict(user),
        "latest_order": {
            "status": latest_order.status,
            "stripe_session_id": latest_order.stripe_session_id,
            "created_at": latest_order.created_at.isoformat() if latest_order else None,
        }
        if latest_order
        else None,
    }


def _mark_event_processed(db: Session, event_id: str, event_type: str) -> bool:
    """返回 True 表示首次处理，False 表示已处理过（幂等）。"""
    existing = db.query(StripeEvent).filter(StripeEvent.event_id == event_id).first()
    if existing:
        return False
    db.add(StripeEvent(event_id=event_id, event_type=event_type))
    db.flush()
    return True


def _fulfill_checkout_session(db: Session, session_obj) -> bool:
    """开通 Pro；返回是否实际更新了会员状态。"""
    session = _stripe_to_dict(session_obj)
    if session.get("payment_status") != "paid":
        return False

    metadata = _stripe_to_dict(session.get("metadata") or {})
    user_id = metadata.get("user_id") or session.get("client_reference_id")
    if not user_id:
        return False

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return False

    stripe_session_id = session.get("id")
    if stripe_session_id:
        order = db.query(CheckoutOrder).filter(CheckoutOrder.stripe_session_id == stripe_session_id).first()
        if order:
            order.status = "paid"
            if session.get("amount_total") is not None:
                order.amount = session["amount_total"]
            if session.get("currency"):
                order.currency = session["currency"]

    activated = False
    if not user.is_pro:
        user.is_pro = True
        user.pro_purchased_at = datetime.now(timezone.utc)
        activated = True

    customer_id = session.get("customer")
    if customer_id and not user.stripe_customer_id:
        user.stripe_customer_id = customer_id

    return activated


def _sync_user_pending_checkout(db: Session, user: User) -> bool:
    """从 Stripe 拉取 pending 订单状态（Webhook 失败时的兜底）。"""
    if user.is_pro or not STRIPE_SECRET_KEY:
        return False

    pending_orders = (
        db.query(CheckoutOrder)
        .filter(CheckoutOrder.user_id == user.id, CheckoutOrder.status == "pending")
        .order_by(CheckoutOrder.created_at.desc())
        .all()
    )
    for order in pending_orders:
        try:
            session = stripe.checkout.Session.retrieve(order.stripe_session_id)
        except stripe.error.StripeError:
            continue
        if session.status == "complete" and session.payment_status == "paid":
            return _fulfill_checkout_session(db, session)
        if session.status == "expired":
            order.status = "expired"
    return False


@router.post("/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    if not STRIPE_WEBHOOK_SECRET:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Webhook 未配置")

    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    if not sig_header:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="缺少 Stripe 签名")

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, STRIPE_WEBHOOK_SECRET)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="无效请求体") from exc
    except stripe.error.SignatureVerificationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="签名验证失败") from exc

    event_id = event["id"]
    event_type = event["type"]

    if not _mark_event_processed(db, event_id, event_type):
        db.commit()
        return {"received": True, "duplicate": True}

    try:
        if event_type == "checkout.session.completed":
            _fulfill_checkout_session(db, event["data"]["object"])
        elif event_type == "charge.refunded":
            charge = _stripe_to_dict(event["data"]["object"])
            payment_intent_id = charge.get("payment_intent")
            if payment_intent_id:
                sessions = stripe.checkout.Session.list(payment_intent=payment_intent_id, limit=1)
                if sessions.data:
                    _revoke_pro_from_session(db, sessions.data[0])
    except Exception as exc:
        logger.exception("Webhook 处理失败: %s %s", event_type, event_id)
        db.rollback()
        db.query(StripeEvent).filter(StripeEvent.event_id == event_id).delete()
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Webhook 处理失败: {exc}",
        ) from exc

    db.commit()
    return {"received": True}


def _revoke_pro_from_session(db: Session, session_obj) -> None:
    session = _stripe_to_dict(session_obj)
    metadata = _stripe_to_dict(session.get("metadata") or {})
    user_id = metadata.get("user_id") or session.get("client_reference_id")
    if not user_id:
        return
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.is_pro = False
        user.pro_purchased_at = None


def register_payment_routes(app) -> None:
    app.include_router(router)
