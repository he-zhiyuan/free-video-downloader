"""用户注册、登录与资料 API。"""
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from auth_utils import create_access_token, get_current_user, hash_password, user_to_dict, verify_password
from database import User, get_db, init_db
from summary_access import get_device_id, get_optional_user, get_summary_quota

router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    success: bool = True
    access_token: str
    token_type: str = "bearer"
    user: dict


@router.post("/register", response_model=AuthResponse)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    email = req.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"success": False, "error": "EMAIL_EXISTS", "message": "该邮箱已注册"},
        )
    user = User(email=email, password_hash=hash_password(req.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id)
    return AuthResponse(access_token=token, user=user_to_dict(user))


@router.post("/login", response_model=AuthResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    email = req.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"success": False, "error": "INVALID_CREDENTIALS", "message": "邮箱或密码错误"},
        )
    token = create_access_token(user.id)
    return AuthResponse(access_token=token, user=user_to_dict(user))


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"success": True, "user": user_to_dict(user)}


@router.get("/summary-quota")
def summary_quota(
    request: Request,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    device_id = get_device_id(request)
    quota = get_summary_quota(db, user, device_id)
    return {"success": True, "quota": quota}


def register_auth_routes(app) -> None:
    init_db()
    app.include_router(router)
