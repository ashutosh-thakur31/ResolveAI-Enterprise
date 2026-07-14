"""
Ticket lifecycle endpoints.

Creation flow (POST /api/tickets):
  1. Save any uploaded attachment (screenshot / PDF / image) to disk.
  2. Run the AI engine: category, priority, confidence, urgency, estimated
     resolution time, similar-ticket search, duplicate detection.
  3. Compute the SLA deadline from priority.
  4. Run the smart assignment engine against available engineers; assign,
     or queue if nobody is free.
  5. Write a ticket_history row, create notifications/emails for the
     employee (+ engineer, if assigned).

Voice tickets: true offline speech-to-text needs a heavyweight model, which
conflicts with the "no large downloads" constraint, so `/voice` accepts a
`transcript` string (produced client-side, e.g. via the browser's Web Speech
API, or by any STT service the frontend wires up) and reuses the exact same
AI + assignment pipeline as a normal ticket. The audio file itself, if sent,
is stored as the ticket attachment for reference.
"""
import os
import shutil
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import settings
from app.models.models import (
    Ticket, TicketHistory, User, EngineerProfile, Assignment,
    ChatMessage, Feedback, KnowledgeBase,
)
from app.models.enums import TicketStatus, TicketPriority, UserRole, NotificationType, EscalationLevel
from app.schemas.schemas import (
    TicketOut, TicketUpdate, TicketHistoryOut, TicketRejectRequest,
    ChatMessageCreate, ChatMessageOut, FeedbackCreate, TicketAIAnalysis,
)
from app.api.deps import get_current_user, require_engineer_or_above
from app.services.ai_engine import analyze_ticket
from app.services.assignment_engine import assign_engineer, EngineerCandidate
from app.services.sla_engine import calculate_sla_deadline
from app.services.notification_service import notify
from app.services.code_generator import generate_ticket_number
from app.services.ocr_service import is_image_file, extract_text_from_image

router = APIRouter(prefix="/api/tickets", tags=["Tickets"])


def _save_upload(file: Optional[UploadFile]) -> Optional[str]:
    if not file:
        return None
    upload_dir = os.path.join(settings.UPLOAD_DIR, "tickets")
    os.makedirs(upload_dir, exist_ok=True)
    safe_name = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{file.filename}"
    path = os.path.join(upload_dir, safe_name)
    with open(path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return path


def _recent_tickets_corpus(db: Session, category=None, limit: int = 200) -> List[tuple]:
    query = db.query(Ticket.id, Ticket.description)
    if category:
        query = query.filter(Ticket.category == category)
    rows = query.order_by(Ticket.created_at.desc()).limit(limit).all()
    return [(r[0], r[1]) for r in rows]


def _build_engineer_candidates(db: Session, department_id: Optional[int]) -> List[EngineerCandidate]:
    query = (
        db.query(EngineerProfile, User)
        .join(User, User.id == EngineerProfile.user_id)
        .filter(User.role == UserRole.ENGINEER, User.is_active == True, User.is_blocked == False)  # noqa: E712
    )
    if department_id:
        # Prefer same-department engineers; fall back to all engineers if none found.
        scoped = query.filter(User.department_id == department_id).all()
        rows = scoped if scoped else query.all()
    else:
        rows = query.all()

    candidates = []
    for profile, user in rows:
        skills = [s.strip() for s in (profile.skills or "").split(",") if s.strip()]
        candidates.append(EngineerCandidate(
            user_id=user.id,
            skills=skills,
            experience_years=profile.experience_years or 0,
            current_workload=profile.current_workload or 0,
            max_capacity=profile.max_capacity or 5,
            is_available=profile.is_available,
            is_online=profile.is_online,
            avg_resolution_time_hours=profile.avg_resolution_time_hours or 0,
            avg_rating=profile.avg_rating or 0,
        ))
    return candidates


def _attempt_assignment(db: Session, ticket: Ticket) -> Optional[str]:
    """Runs the assignment engine and mutates ticket/engineer state. Returns a human-readable reason string."""
    candidates = _build_engineer_candidates(db, ticket.department_id)
    decision = assign_engineer(ticket.category, ticket.priority, candidates)

    if decision.queued or decision.engineer_id is None:
        ticket.status = TicketStatus.QUEUED
        db.add(ticket)
        db.commit()
        return decision.reason

    engineer_profile = db.query(EngineerProfile).filter(EngineerProfile.user_id == decision.engineer_id).first()
    engineer_user = db.query(User).filter(User.id == decision.engineer_id).first()

    ticket.assigned_engineer_id = decision.engineer_id
    ticket.status = TicketStatus.ASSIGNED
    db.add(ticket)

    if engineer_profile:
        engineer_profile.current_workload = (engineer_profile.current_workload or 0) + 1
        db.add(engineer_profile)

    db.add(Assignment(ticket_id=ticket.id, engineer_id=decision.engineer_id, match_score=decision.score, accepted=None))
    db.commit()

    if engineer_user:
        notify(
            db,
            user_id=engineer_user.id,
            user_email=engineer_user.email,
            notif_type=NotificationType.TICKET_ASSIGNED,
            title=f"New ticket assigned: {ticket.ticket_number}",
            message=f"You have been assigned '{ticket.issue_title}' ({ticket.priority.value} priority). Match score: {decision.score}.",
            related_ticket_id=ticket.id,
        )
    return decision.reason


def _record_history(db: Session, ticket: Ticket, actor_id: Optional[int], old_status, new_status, note: str = ""):
    db.add(TicketHistory(
        ticket_id=ticket.id,
        changed_by_id=actor_id,
        old_status=old_status.value if hasattr(old_status, "value") else old_status,
        new_status=new_status.value if hasattr(new_status, "value") else new_status,
        note=note,
    ))
    db.commit()


def _create_ticket_core(
    db: Session,
    current_user: User,
    issue_title: str,
    description: str,
    department_id: Optional[int],
    branch_id: Optional[int],
    attachment_path: Optional[str],
) -> Ticket:
    ticket_number = generate_ticket_number(db)
    department_id = department_id or current_user.department_id
    branch_id = branch_id or current_user.branch_id

    # Build the similarity corpus BEFORE inserting the new ticket, so it can
    # never end up comparing the ticket against itself (which would always
    # score a perfect/near-perfect "duplicate" match).
    corpus = _recent_tickets_corpus(db)

    ticket = Ticket(
        ticket_number=ticket_number,
        employee_id=current_user.id,
        department_id=department_id,
        branch_id=branch_id,
        issue_title=issue_title,
        description=description,
        attachment_path=attachment_path,
        status=TicketStatus.OPEN,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    # --- OCR (screenshots only) ---
    # If the attachment is a screenshot/image, pull any visible error text out
    # of it and feed that into classification alongside the typed description.
    # This never overwrites what the employee actually typed — it only adds
    # signal for the AI, and is stored separately for transparency/debugging.
    ocr_text = ""
    if attachment_path and is_image_file(attachment_path):
        ocr_text = extract_text_from_image(attachment_path)
        if ocr_text:
            ticket.ocr_extracted_text = ocr_text
            db.add(ticket)
            db.commit()
            db.refresh(ticket)

    # --- AI analysis ---
    analysis_text = description if not ocr_text else f"{description}\nScreenshot text: {ocr_text}"
    result = analyze_ticket(issue_title, analysis_text, corpus)

    ticket.category = result.category
    ticket.priority = result.priority
    ticket.ai_confidence_score = result.confidence_score
    ticket.ai_urgency_score = result.urgency_score
    ticket.estimated_resolution_hours = result.estimated_resolution_hours
    ticket.sla_deadline = calculate_sla_deadline(result.priority, ticket.created_at)

    if result.is_possible_duplicate:
        ticket.duplicate_of_ticket_id = result.duplicate_ticket_id

    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    _record_history(db, ticket, current_user.id, None, TicketStatus.OPEN, note="Ticket created; AI analysis complete.")

    notify(
        db,
        user_id=current_user.id,
        user_email=current_user.email,
        notif_type=NotificationType.TICKET_CREATED,
        title=f"Ticket {ticket.ticket_number} created",
        message=f"Your ticket '{issue_title}' was created and classified as {result.category.value} / {result.priority.value} priority.",
        related_ticket_id=ticket.id,
    )

    # --- Assignment ---
    reason = _attempt_assignment(db, ticket)
    _record_history(db, ticket, None, ticket.status, ticket.status, note=f"Assignment engine: {reason}")

    db.refresh(ticket)
    return ticket


@router.post("", response_model=TicketOut, status_code=201)
def create_ticket(
    issue_title: str = Form(...),
    description: str = Form(...),
    department_id: Optional[int] = Form(None),
    branch_id: Optional[int] = Form(None),
    attachment: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    attachment_path = _save_upload(attachment)
    return _create_ticket_core(db, current_user, issue_title, description, department_id, branch_id, attachment_path)


@router.post("/voice", response_model=TicketOut, status_code=201)
def create_voice_ticket(
    transcript: str = Form(..., description="Speech-to-text transcript of the reported issue"),
    issue_title: Optional[str] = Form(None),
    department_id: Optional[int] = Form(None),
    branch_id: Optional[int] = Form(None),
    audio: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    attachment_path = _save_upload(audio)
    title = issue_title or (transcript[:80] + ("..." if len(transcript) > 80 else ""))
    return _create_ticket_core(db, current_user, title, transcript, department_id, branch_id, attachment_path)


@router.get("", response_model=List[TicketOut])
def list_tickets(
    status_filter: Optional[TicketStatus] = Query(None, alias="status"),
    priority: Optional[TicketPriority] = Query(None),
    department_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Ticket)

    if current_user.role == UserRole.EMPLOYEE:
        query = query.filter(Ticket.employee_id == current_user.id)
    elif current_user.role == UserRole.ENGINEER:
        query = query.filter(Ticket.assigned_engineer_id == current_user.id)
    elif current_user.role == UserRole.TEAM_LEAD:
        if current_user.department_id:
            query = query.filter(Ticket.department_id == current_user.department_id)
    # manager / super_admin see everything

    if status_filter:
        query = query.filter(Ticket.status == status_filter)
    if priority:
        query = query.filter(Ticket.priority == priority)
    if department_id:
        query = query.filter(Ticket.department_id == department_id)

    return query.order_by(Ticket.created_at.desc()).all()


def _get_ticket_or_404(db: Session, ticket_id: int) -> Ticket:
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    return ticket


def _assert_ticket_access(ticket: Ticket, user: User):
    if user.role in (UserRole.SUPER_ADMIN, UserRole.MANAGER):
        return
    if user.role == UserRole.TEAM_LEAD and ticket.department_id == user.department_id:
        return
    if user.role == UserRole.ENGINEER and ticket.assigned_engineer_id == user.id:
        return
    if user.role == UserRole.EMPLOYEE and ticket.employee_id == user.id:
        return
    raise HTTPException(status_code=403, detail="You do not have access to this ticket.")


@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(ticket_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ticket = _get_ticket_or_404(db, ticket_id)
    _assert_ticket_access(ticket, current_user)
    return ticket


@router.put("/{ticket_id}", response_model=TicketOut)
def update_ticket(
    ticket_id: int,
    payload: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = _get_ticket_or_404(db, ticket_id)
    _assert_ticket_access(ticket, current_user)

    if current_user.role == UserRole.EMPLOYEE and ticket.status not in (TicketStatus.OPEN, TicketStatus.QUEUED):
        raise HTTPException(status_code=400, detail="Ticket can only be edited while open or queued.")

    old_status = ticket.status
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(ticket, field, value)
    db.commit()
    db.refresh(ticket)

    if payload.status and payload.status != old_status:
        _record_history(db, ticket, current_user.id, old_status, payload.status)
    return ticket


@router.post("/{ticket_id}/accept", response_model=TicketOut)
def accept_ticket(ticket_id: int, db: Session = Depends(get_db), current_user: User = Depends(require_engineer_or_above)):
    ticket = _get_ticket_or_404(db, ticket_id)
    if ticket.assigned_engineer_id != current_user.id:
        raise HTTPException(status_code=403, detail="This ticket is not assigned to you.")

    assignment = (
        db.query(Assignment)
        .filter(Assignment.ticket_id == ticket.id, Assignment.engineer_id == current_user.id)
        .order_by(Assignment.assigned_at.desc())
        .first()
    )
    if assignment:
        assignment.accepted = True
        assignment.decided_at = datetime.utcnow()
        db.add(assignment)

    old_status = ticket.status
    ticket.status = TicketStatus.IN_PROGRESS
    db.commit()
    db.refresh(ticket)
    _record_history(db, ticket, current_user.id, old_status, ticket.status, note="Engineer accepted the ticket.")
    return ticket


@router.post("/{ticket_id}/reject", response_model=TicketOut)
def reject_ticket(
    ticket_id: int,
    payload: TicketRejectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_engineer_or_above),
):
    ticket = _get_ticket_or_404(db, ticket_id)
    if ticket.assigned_engineer_id != current_user.id:
        raise HTTPException(status_code=403, detail="This ticket is not assigned to you.")

    assignment = (
        db.query(Assignment)
        .filter(Assignment.ticket_id == ticket.id, Assignment.engineer_id == current_user.id)
        .order_by(Assignment.assigned_at.desc())
        .first()
    )
    if assignment:
        assignment.accepted = False
        assignment.rejection_reason = payload.reason
        assignment.decided_at = datetime.utcnow()
        db.add(assignment)

    # free up the rejecting engineer's workload slot
    profile = db.query(EngineerProfile).filter(EngineerProfile.user_id == current_user.id).first()
    if profile and profile.current_workload > 0:
        profile.current_workload -= 1
        db.add(profile)

    old_status = ticket.status
    ticket.assigned_engineer_id = None
    ticket.status = TicketStatus.OPEN
    db.commit()
    db.refresh(ticket)

    _record_history(db, ticket, current_user.id, old_status, ticket.status, note=f"Engineer rejected: {payload.reason}")

    # automatically re-assign to the next best available engineer
    reason = _attempt_assignment(db, ticket)
    _record_history(db, ticket, None, ticket.status, ticket.status, note=f"Re-assignment engine: {reason}")
    db.refresh(ticket)
    return ticket


@router.put("/{ticket_id}/status", response_model=TicketOut)
def update_status(
    ticket_id: int,
    new_status: TicketStatus,
    resolution_note: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_engineer_or_above),
):
    ticket = _get_ticket_or_404(db, ticket_id)
    if current_user.role == UserRole.ENGINEER and ticket.assigned_engineer_id != current_user.id:
        raise HTTPException(status_code=403, detail="This ticket is not assigned to you.")

    old_status = ticket.status
    ticket.status = new_status

    if new_status == TicketStatus.RESOLVED and ticket.assigned_engineer_id:
        profile = db.query(EngineerProfile).filter(EngineerProfile.user_id == ticket.assigned_engineer_id).first()
        if profile:
            resolved_hours = (datetime.utcnow() - ticket.created_at).total_seconds() / 3600
            total_prev = profile.tickets_resolved_total or 0
            profile.avg_resolution_time_hours = (
                ((profile.avg_resolution_time_hours or 0) * total_prev + resolved_hours) / (total_prev + 1)
            )
            profile.tickets_resolved_total = total_prev + 1
            if profile.current_workload > 0:
                profile.current_workload -= 1
            db.add(profile)

        # feed this resolved+labeled ticket into the knowledge base for future search/chatbot use
        db.add(KnowledgeBase(
            title=ticket.issue_title,
            category=ticket.category,
            problem=ticket.description,
            solution=resolution_note or "Resolved by engineer — see ticket history for details.",
            tags=ticket.category.value if ticket.category else None,
            source_ticket_id=ticket.id,
        ))

    db.commit()
    db.refresh(ticket)
    _record_history(db, ticket, current_user.id, old_status, new_status, note=resolution_note or "")
    return ticket


@router.post("/{ticket_id}/close", response_model=TicketOut)
def close_ticket(ticket_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ticket = _get_ticket_or_404(db, ticket_id)
    if current_user.role == UserRole.EMPLOYEE and ticket.employee_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only close your own tickets.")

    old_status = ticket.status
    ticket.status = TicketStatus.CLOSED
    ticket.closed_at = datetime.utcnow()
    db.commit()
    db.refresh(ticket)

    _record_history(db, ticket, current_user.id, old_status, ticket.status, note="Ticket closed by employee.")

    notify(
        db,
        user_id=ticket.employee_id,
        user_email=ticket.employee.email,
        notif_type=NotificationType.TICKET_CLOSED,
        title=f"Ticket {ticket.ticket_number} closed",
        message=f"Your ticket '{ticket.issue_title}' has been closed.",
        related_ticket_id=ticket.id,
    )
    return ticket


@router.get("/{ticket_id}/history", response_model=List[TicketHistoryOut])
def get_ticket_history(ticket_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ticket = _get_ticket_or_404(db, ticket_id)
    _assert_ticket_access(ticket, current_user)
    return db.query(TicketHistory).filter(TicketHistory.ticket_id == ticket_id).order_by(TicketHistory.created_at).all()


@router.get("/{ticket_id}/analysis", response_model=TicketAIAnalysis)
def get_ticket_analysis(ticket_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Re-runs the AI pipeline read-only, useful for showing 'similar tickets' fresh in the UI."""
    ticket = _get_ticket_or_404(db, ticket_id)
    _assert_ticket_access(ticket, current_user)
    corpus = _recent_tickets_corpus(db, category=ticket.category)
    corpus = [c for c in corpus if c[0] != ticket.id]
    result = analyze_ticket(ticket.issue_title, ticket.description, corpus)
    return TicketAIAnalysis(
        category=result.category,
        priority=result.priority,
        confidence_score=result.confidence_score,
        urgency_score=result.urgency_score,
        estimated_resolution_hours=result.estimated_resolution_hours,
        similar_ticket_ids=[s.ticket_id for s in result.similar_tickets],
        is_possible_duplicate=result.is_possible_duplicate,
        duplicate_ticket_id=result.duplicate_ticket_id,
    )


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------
@router.post("/{ticket_id}/chat", response_model=ChatMessageOut)
def send_chat_message(
    ticket_id: int,
    payload: ChatMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = _get_ticket_or_404(db, ticket_id)
    _assert_ticket_access(ticket, current_user)

    msg = ChatMessage(ticket_id=ticket_id, sender_id=current_user.id, message=payload.message)
    db.add(msg)
    db.commit()
    db.refresh(msg)

    recipient = ticket.assigned_engineer if current_user.id == ticket.employee_id else ticket.employee
    if recipient:
        notify(
            db,
            user_id=recipient.id,
            user_email=recipient.email,
            notif_type=NotificationType.CHAT_MESSAGE,
            title=f"New message on ticket {ticket.ticket_number}",
            message=payload.message[:200],
            related_ticket_id=ticket.id,
        )
    return msg


@router.get("/{ticket_id}/chat", response_model=List[ChatMessageOut])
def get_chat_messages(ticket_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ticket = _get_ticket_or_404(db, ticket_id)
    _assert_ticket_access(ticket, current_user)
    return db.query(ChatMessage).filter(ChatMessage.ticket_id == ticket_id).order_by(ChatMessage.created_at).all()


# ---------------------------------------------------------------------------
# Feedback
# ---------------------------------------------------------------------------
@router.post("/{ticket_id}/feedback")
def submit_feedback(
    ticket_id: int,
    payload: FeedbackCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = _get_ticket_or_404(db, ticket_id)
    if ticket.employee_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the reporting employee can leave feedback.")
    if ticket.status != TicketStatus.CLOSED:
        raise HTTPException(status_code=400, detail="Feedback can only be submitted for closed tickets.")
    if db.query(Feedback).filter(Feedback.ticket_id == ticket_id).first():
        raise HTTPException(status_code=400, detail="Feedback already submitted for this ticket.")

    feedback = Feedback(ticket_id=ticket_id, employee_id=current_user.id, rating=payload.rating, comment=payload.comment)
    db.add(feedback)

    if ticket.assigned_engineer_id:
        profile = db.query(EngineerProfile).filter(EngineerProfile.user_id == ticket.assigned_engineer_id).first()
        if profile:
            all_ratings = db.query(Feedback).join(Ticket, Ticket.id == Feedback.ticket_id).filter(
                Ticket.assigned_engineer_id == ticket.assigned_engineer_id
            ).all()
            ratings = [f.rating for f in all_ratings] + [payload.rating]
            profile.avg_rating = round(sum(ratings) / len(ratings), 2)
            db.add(profile)

    db.commit()
    return {"message": "Thank you for your feedback."}
