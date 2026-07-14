"""
User management endpoints.

Super Admin gets full CRUD + block/unblock + password reset on any account.
Every user can view/update their own engineer profile if they are an engineer.
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import hash_password
from app.models.models import User, EngineerProfile, AuditLog
from app.models.enums import UserRole
from app.schemas.schemas import (
    UserOut,
    UserUpdateRequest,
    AdminUserActionResponse,
    EngineerProfileOut,
    EngineerProfileUpdate,
)
from app.api.deps import get_current_user, require_admin

router = APIRouter(prefix="/api/users", tags=["Users"])


def _log(db: Session, actor_id: int, action: str, entity: str, entity_id: int, details: str = ""):
    db.add(AuditLog(user_id=actor_id, action=action, entity=entity, entity_id=entity_id, details=details))
    db.commit()


@router.get("", response_model=List[UserOut])
def list_users(
    role: Optional[UserRole] = Query(None),
    department_id: Optional[int] = Query(None),
    branch_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    if department_id:
        query = query.filter(User.department_id == department_id)
    if branch_id:
        query = query.filter(User.branch_id == branch_id)
    return query.order_by(User.created_at.desc()).all()


@router.get("/{user_id}", response_model=UserOut)
def get_user(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role != UserRole.SUPER_ADMIN and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Not permitted to view this user.")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    return user


@router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    was_engineer = user.role == UserRole.ENGINEER
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)

    if not was_engineer and user.role == UserRole.ENGINEER and not user.engineer_profile:
        db.add(EngineerProfile(user_id=user.id))
        db.commit()

    _log(db, current_user.id, "update_user", "user", user.id)
    return user


@router.delete("/{user_id}", response_model=AdminUserActionResponse)
def delete_user(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    db.delete(user)
    db.commit()
    _log(db, current_user.id, "delete_user", "user", user_id)
    return AdminUserActionResponse(success=True, message=f"User {user_id} deleted.")


@router.post("/{user_id}/block", response_model=AdminUserActionResponse)
def block_user(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.is_blocked = True
    db.commit()
    _log(db, current_user.id, "block_user", "user", user_id)
    return AdminUserActionResponse(success=True, message=f"User {user_id} blocked.")


@router.post("/{user_id}/unblock", response_model=AdminUserActionResponse)
def unblock_user(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.is_blocked = False
    db.commit()
    _log(db, current_user.id, "unblock_user", "user", user_id)
    return AdminUserActionResponse(success=True, message=f"User {user_id} unblocked.")


@router.post("/{user_id}/reset-password", response_model=AdminUserActionResponse)
def admin_reset_password(
    user_id: int,
    new_password: str = Query(..., min_length=8),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.hashed_password = hash_password(new_password)
    db.commit()
    _log(db, current_user.id, "admin_reset_password", "user", user_id)
    return AdminUserActionResponse(success=True, message=f"Password reset for user {user_id}.")


# ---------------------------------------------------------------------------
# Engineer profile
# ---------------------------------------------------------------------------
@router.get("/{user_id}/engineer-profile", response_model=EngineerProfileOut)
def get_engineer_profile(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    profile = db.query(EngineerProfile).filter(EngineerProfile.user_id == user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Engineer profile not found.")
    return profile


@router.put("/{user_id}/engineer-profile", response_model=EngineerProfileOut)
def update_engineer_profile(
    user_id: int,
    payload: EngineerProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.id != user_id and current_user.role not in (UserRole.SUPER_ADMIN, UserRole.MANAGER, UserRole.TEAM_LEAD):
        raise HTTPException(status_code=403, detail="Not permitted to update this profile.")

    profile = db.query(EngineerProfile).filter(EngineerProfile.user_id == user_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Engineer profile not found.")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return profile


@router.get("/engineers/list", response_model=List[EngineerProfileOut])
def list_engineers(
    department_id: Optional[int] = Query(None),
    only_available: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(EngineerProfile).join(User, User.id == EngineerProfile.user_id)
    if department_id:
        query = query.filter(User.department_id == department_id)
    if only_available:
        query = query.filter(EngineerProfile.is_available == True)  # noqa: E712
    return query.all()
