"""
Authentication endpoints: register, login, token refresh, email verification,
forgot/reset password, change password.

Email-verification and password-reset tokens are short-lived JWTs (type
"verify_email" / "reset_password") rather than separate DB tables, keeping
the schema simpler while still being real, expiring, single-purpose tokens.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Request
from jose import JWTError
from sqlalchemy.orm import Session
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.database import get_db
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    create_special_token,
    decode_token,
)
from app.models.models import User, EngineerProfile
from app.models.enums import UserRole, NotificationType
from app.schemas.schemas import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    RefreshRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    ChangePasswordRequest,
    VerifyEmailRequest,
    UserOut,
)
from app.services.code_generator import generate_employee_code
from app.services.notification_service import notify, send_email
from app.api.deps import get_current_user

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
limiter = Limiter(key_func=get_remote_address)


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
def register(request: Request, payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    employee_code = generate_employee_code(db, payload.role.value)

    user = User(
        employee_code=employee_code,
        full_name=payload.full_name,
        email=payload.email,
        phone=payload.phone,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        department_id=payload.department_id,
        branch_id=payload.branch_id,
        designation=payload.designation,
        is_verified=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    if payload.role == UserRole.ENGINEER:
        db.add(EngineerProfile(user_id=user.id))
        db.commit()

    verify_token = create_special_token(user.id, "verify_email", minutes=60 * 24)
    send_email(
        user.email,
        "Verify your ResolveAI account",
        f"Welcome {user.full_name}! Verify your account using this token (valid 24h): {verify_token}",
    )

    notify(
        db,
        user_id=user.id,
        user_email=user.email,
        notif_type=NotificationType.ACCOUNT_CREATED,
        title="Account created",
        message=f"Welcome to ResolveAI, {user.full_name}. Your employee code is {employee_code}.",
    )

    return user


@router.post("/verify-email", response_model=UserOut)
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.token)
        if decoded.get("type") != "verify_email":
            raise HTTPException(status_code=400, detail="Invalid token type.")
        user_id = int(decoded["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid or expired verification token.")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    user.is_verified = True
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
@limiter.limit("10/minute")
def login(request: Request, payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    if user.is_blocked or not user.is_active:
        raise HTTPException(status_code=403, detail="Account is inactive or blocked.")

    return TokenResponse(
        access_token=create_access_token(user.id, user.role.value),
        refresh_token=create_refresh_token(user.id),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.refresh_token)
        if decoded.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type.")
        user_id = int(decoded["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token.")

    user = db.query(User).filter(User.id == user_id).first()
    if not user or user.is_blocked or not user.is_active:
        raise HTTPException(status_code=401, detail="User no longer active.")

    return TokenResponse(
        access_token=create_access_token(user.id, user.role.value),
        refresh_token=create_refresh_token(user.id),
    )


@router.post("/forgot-password")
@limiter.limit("5/minute")
def forgot_password(request: Request, payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    # Always return a generic response to avoid leaking which emails are registered.
    if user:
        reset_token = create_special_token(user.id, "reset_password", minutes=30)
        send_email(
            user.email,
            "Reset your ResolveAI password",
            f"Use this token (valid 30 minutes) to reset your password: {reset_token}",
        )
    return {"message": "If that email exists in our system, a password reset link has been sent."}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.token)
        if decoded.get("type") != "reset_password":
            raise HTTPException(status_code=400, detail="Invalid token type.")
        user_id = int(decoded["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid or expired reset token.")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    user.hashed_password = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password has been reset successfully."}


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not verify_password(payload.old_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Old password is incorrect.")
    current_user.hashed_password = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password changed successfully."}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
