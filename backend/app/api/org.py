"""Department and branch management (Super Admin creates/deletes; everyone can list)."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.models import Department, Branch, User
from app.schemas.schemas import DepartmentCreate, DepartmentOut, BranchCreate, BranchOut, AdminUserActionResponse
from app.api.deps import get_current_user, require_admin

router = APIRouter(prefix="/api", tags=["Departments & Branches"])


@router.get("/departments", response_model=List[DepartmentOut])
def list_departments(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Department).all()


@router.post("/departments", response_model=DepartmentOut)
def create_department(payload: DepartmentCreate, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    if db.query(Department).filter(Department.name == payload.name).first():
        raise HTTPException(status_code=400, detail="Department already exists.")
    dept = Department(**payload.model_dump())
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return dept


@router.delete("/departments/{department_id}", response_model=AdminUserActionResponse)
def delete_department(department_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    dept = db.query(Department).filter(Department.id == department_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found.")
    db.delete(dept)
    db.commit()
    return AdminUserActionResponse(success=True, message="Department deleted.")


@router.get("/branches", response_model=List[BranchOut])
def list_branches(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Branch).all()


@router.post("/branches", response_model=BranchOut)
def create_branch(payload: BranchCreate, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    if db.query(Branch).filter(Branch.name == payload.name).first():
        raise HTTPException(status_code=400, detail="Branch already exists.")
    branch = Branch(**payload.model_dump())
    db.add(branch)
    db.commit()
    db.refresh(branch)
    return branch


@router.delete("/branches/{branch_id}", response_model=AdminUserActionResponse)
def delete_branch(branch_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    branch = db.query(Branch).filter(Branch.id == branch_id).first()
    if not branch:
        raise HTTPException(status_code=404, detail="Branch not found.")
    db.delete(branch)
    db.commit()
    return AdminUserActionResponse(success=True, message="Branch deleted.")
