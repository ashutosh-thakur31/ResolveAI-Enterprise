"""
Resume endpoints: upload a real resume (PDF text is extracted with PyMuPDF),
or auto-generate a realistic fictional resume + PDF for an
engineer/employee who doesn't have one. Either path is run through the same
`resume_parser.parse_resume_text` AI extraction so the stored structured
data (skills, experience, certifications, expertise score) is always
AI-derived rather than duplicated logic.
"""
import os
from typing import List, Optional

import fitz  # PyMuPDF
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import settings
from app.models.models import User, Resume, EngineerProfile
from app.schemas.schemas import ResumeOut
from app.api.deps import get_current_user, require_admin
from app.services.resume_parser import parse_resume_text
from app.services.resume_generator import generate_and_render

router = APIRouter(prefix="/api/resumes", tags=["Resumes"])


def _extract_pdf_text(path: str) -> str:
    text_parts = []
    with fitz.open(path) as doc:
        for page in doc:
            text_parts.append(page.get_text())
    return "\n".join(text_parts)


def _store_parsed_resume(db: Session, user: User, raw_text: str, file_path: Optional[str]) -> Resume:
    parsed = parse_resume_text(raw_text)

    resume = Resume(
        user_id=user.id,
        file_path=file_path,
        raw_text=raw_text,
        extracted_skills=", ".join(parsed.skills),
        extracted_experience_years=parsed.experience_years,
        extracted_certifications=", ".join(parsed.certifications),
        extracted_department=user.department.name if user.department else None,
        extracted_designation=parsed.designation,
        expertise_score=parsed.expertise_score,
    )
    db.add(resume)

    profile = db.query(EngineerProfile).filter(EngineerProfile.user_id == user.id).first()
    if profile:
        profile.skills = resume.extracted_skills
        profile.certifications = resume.extracted_certifications
        profile.experience_years = resume.extracted_experience_years
        profile.expertise_score = resume.expertise_score
        db.add(profile)

    db.commit()
    db.refresh(resume)
    return resume


@router.post("/upload", response_model=ResumeOut)
def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF resumes are supported for upload.")

    upload_dir = os.path.join(settings.UPLOAD_DIR, "resumes")
    os.makedirs(upload_dir, exist_ok=True)
    path = os.path.join(upload_dir, f"user_{current_user.id}_{file.filename}")
    with open(path, "wb") as f:
        f.write(file.file.read())

    raw_text = _extract_pdf_text(path)
    if not raw_text.strip():
        raise HTTPException(status_code=400, detail="Could not extract any text from this PDF (is it scanned/image-only?).")

    return _store_parsed_resume(db, current_user, raw_text, path)


@router.post("/generate/{user_id}", response_model=ResumeOut)
def generate_resume(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    """Auto-generates a realistic fictional resume for a user who doesn't have one yet."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    generated = generate_and_render(user.full_name, settings.UPLOAD_DIR, designation=user.designation)
    return _store_parsed_resume(db, user, generated.text, generated.pdf_path)


@router.get("/user/{user_id}", response_model=List[ResumeOut])
def get_resumes_for_user(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role.value not in ("super_admin", "manager", "team_lead") and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Not permitted to view this user's resumes.")
    return db.query(Resume).filter(Resume.user_id == user_id).order_by(Resume.created_at.desc()).all()


@router.get("/{resume_id}/download")
def download_resume(resume_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume or not resume.file_path or not os.path.exists(resume.file_path):
        raise HTTPException(status_code=404, detail="Resume file not found.")
    if current_user.role.value not in ("super_admin", "manager", "team_lead") and current_user.id != resume.user_id:
        raise HTTPException(status_code=403, detail="Not permitted to download this resume.")
    return FileResponse(resume.file_path, filename=os.path.basename(resume.file_path))
