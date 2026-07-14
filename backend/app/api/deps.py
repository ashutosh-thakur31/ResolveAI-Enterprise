"""
Shared FastAPI dependencies: DB session, current-user extraction from JWT,
and role-based access guards used across routers.
"""
from typing import List

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_token
from app.models.models import User
from app.models.enums import UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise credentials_exception
        user_id = int(payload.get("sub"))
    except (JWTError, ValueError, TypeError):
        raise credentials_exception

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exception
    if user.is_blocked or not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive or blocked")
    return user


def require_roles(*allowed_roles: UserRole):
    """Usage: Depends(require_roles(UserRole.MANAGER, UserRole.SUPER_ADMIN))"""

    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role.value}' is not permitted to perform this action.",
            )
        return current_user

    return dependency


# Convenience shorthand dependencies for common role groupings
require_admin = require_roles(UserRole.SUPER_ADMIN)
require_management = require_roles(UserRole.SUPER_ADMIN, UserRole.MANAGER, UserRole.TEAM_LEAD)
require_engineer_or_above = require_roles(UserRole.SUPER_ADMIN, UserRole.MANAGER, UserRole.TEAM_LEAD, UserRole.ENGINEER)
