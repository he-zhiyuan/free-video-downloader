"""AI 总结试用额度与访问控制。"""
from typing import Any

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from auth_utils import decode_token
from database import GuestTrial, User, get_db
from membership_config import FREE_USER_TRIAL_LIMIT, GUEST_TRIAL_LIMIT

_bearer = HTTPBearer(auto_error=False)


def get_device_id(request: Request) -> str | None:
    device_id = (request.headers.get("X-Device-Id") or "").strip()
    if device_id and 8 <= len(device_id) <= 64:
        return device_id
    return None


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User | None:
    if not credentials or not credentials.credentials:
        return None
    user_id = decode_token(credentials.credentials)
    if not user_id:
        return None
    return db.query(User).filter(User.id == user_id).first()


def get_summary_quota(db: Session, user: User | None, device_id: str | None) -> dict[str, Any]:
    if user and user.is_pro:
        return {
            "is_pro": True,
            "is_guest": False,
            "trial_limit": None,
            "trial_used": 0,
            "trial_remaining": None,
            "can_summarize": True,
        }

    if user:
        used = int(user.summary_trial_used or 0)
        remaining = max(0, FREE_USER_TRIAL_LIMIT - used)
        return {
            "is_pro": False,
            "is_guest": False,
            "trial_limit": FREE_USER_TRIAL_LIMIT,
            "trial_used": used,
            "trial_remaining": remaining,
            "can_summarize": remaining > 0,
        }

    if not device_id:
        return {
            "is_pro": False,
            "is_guest": True,
            "trial_limit": GUEST_TRIAL_LIMIT,
            "trial_used": 0,
            "trial_remaining": 0,
            "can_summarize": False,
            "need_device_id": True,
        }

    guest = db.query(GuestTrial).filter(GuestTrial.device_id == device_id).first()
    used = int(guest.summary_trial_used) if guest else 0
    remaining = max(0, GUEST_TRIAL_LIMIT - used)
    return {
        "is_pro": False,
        "is_guest": True,
        "trial_limit": GUEST_TRIAL_LIMIT,
        "trial_used": used,
        "trial_remaining": remaining,
        "can_summarize": remaining > 0,
    }


def consume_summary_trial(db: Session, user: User | None, device_id: str | None) -> None:
    if user:
        if user.is_pro:
            return
        user.summary_trial_used = int(user.summary_trial_used or 0) + 1
        return

    if not device_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "success": False,
                "error": "DEVICE_ID_REQUIRED",
                "message": "请刷新页面后重试",
            },
        )

    guest = db.query(GuestTrial).filter(GuestTrial.device_id == device_id).first()
    if not guest:
        guest = GuestTrial(device_id=device_id, summary_trial_used=0)
        db.add(guest)
    guest.summary_trial_used = int(guest.summary_trial_used or 0) + 1


def require_summary_access(
    request: Request,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> User | None:
    device_id = get_device_id(request)
    quota = get_summary_quota(db, user, device_id)

    if not quota["can_summarize"]:
        if user and not user.is_pro:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "success": False,
                    "error": "TRIAL_EXHAUSTED",
                    "message": f"免费试用次数已用完（共 {FREE_USER_TRIAL_LIMIT} 次），请升级 Pro 继续使用",
                    "quota": quota,
                },
            )
        if not user:
            if not device_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={
                        "success": False,
                        "error": "DEVICE_ID_REQUIRED",
                        "message": "无法识别设备，请刷新页面后重试",
                    },
                )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "success": False,
                    "error": "TRIAL_EXHAUSTED",
                    "message": f"访客免费试用已用完（共 {GUEST_TRIAL_LIMIT} 次），请登录获取更多次数或升级 Pro",
                    "quota": quota,
                },
            )

    consume_summary_trial(db, user, device_id)
    db.commit()
    if user:
        db.refresh(user)
    return user
