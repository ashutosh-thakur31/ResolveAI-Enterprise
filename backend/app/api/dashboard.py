"""
Analytics dashboard endpoints for Managers / Team Leads / Super Admin, plus
PDF and Excel report export.
"""
import io
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session
from openpyxl import Workbook
from fpdf import FPDF

from app.core.database import get_db
from app.models.models import Ticket, User, EngineerProfile, Department, Branch
from app.models.enums import TicketStatus, TicketPriority, UserRole
from app.schemas.schemas import (
    DashboardSummary, CategoryBreakdown, PriorityBreakdown, EngineerPerformanceOut,
)
from app.api.deps import get_current_user, require_management

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard & Analytics"])


@router.get("/summary", response_model=DashboardSummary)
def dashboard_summary(db: Session = Depends(get_db), current_user: User = Depends(require_management)):
    total = db.query(func.count(Ticket.id)).scalar() or 0
    open_count = db.query(func.count(Ticket.id)).filter(Ticket.status.in_(
        [TicketStatus.OPEN, TicketStatus.QUEUED, TicketStatus.ASSIGNED]
    )).scalar() or 0
    in_progress = db.query(func.count(Ticket.id)).filter(Ticket.status == TicketStatus.IN_PROGRESS).scalar() or 0
    closed = db.query(func.count(Ticket.id)).filter(Ticket.status == TicketStatus.CLOSED).scalar() or 0
    critical = db.query(func.count(Ticket.id)).filter(Ticket.priority == TicketPriority.CRITICAL).scalar() or 0

    now = datetime.utcnow()
    breached = db.query(func.count(Ticket.id)).filter(
        Ticket.sla_deadline.isnot(None),
        Ticket.sla_deadline < now,
        Ticket.status.notin_([TicketStatus.CLOSED, TicketStatus.RESOLVED]),
    ).scalar() or 0

    resolved_tickets = db.query(Ticket).filter(Ticket.closed_at.isnot(None)).all()
    if resolved_tickets:
        avg_hours = sum((t.closed_at - t.created_at).total_seconds() / 3600 for t in resolved_tickets) / len(resolved_tickets)
    else:
        avg_hours = 0.0

    return DashboardSummary(
        total_tickets=total,
        open_tickets=open_count,
        in_progress_tickets=in_progress,
        closed_tickets=closed,
        critical_tickets=critical,
        sla_breached=breached,
        avg_resolution_hours=round(avg_hours, 2),
    )


@router.get("/category-breakdown", response_model=List[CategoryBreakdown])
def category_breakdown(db: Session = Depends(get_db), current_user: User = Depends(require_management)):
    rows = db.query(Ticket.category, func.count(Ticket.id)).group_by(Ticket.category).all()
    return [CategoryBreakdown(category=(c.value if c else "unclassified"), count=n) for c, n in rows]


@router.get("/priority-breakdown", response_model=List[PriorityBreakdown])
def priority_breakdown(db: Session = Depends(get_db), current_user: User = Depends(require_management)):
    rows = db.query(Ticket.priority, func.count(Ticket.id)).group_by(Ticket.priority).all()
    return [PriorityBreakdown(priority=(p.value if p else "unclassified"), count=n) for p, n in rows]


@router.get("/engineer-performance", response_model=List[EngineerPerformanceOut])
def engineer_performance(db: Session = Depends(get_db), current_user: User = Depends(require_management)):
    rows = (
        db.query(EngineerProfile, User)
        .join(User, User.id == EngineerProfile.user_id)
        .filter(User.role == UserRole.ENGINEER)
        .all()
    )
    return [
        EngineerPerformanceOut(
            engineer_id=user.id,
            full_name=user.full_name,
            tickets_resolved=profile.tickets_resolved_total or 0,
            avg_resolution_time_hours=profile.avg_resolution_time_hours or 0,
            avg_rating=profile.avg_rating or 0,
            current_workload=profile.current_workload or 0,
        )
        for profile, user in rows
    ]


@router.get("/monthly-trend")
def monthly_trend(months: int = Query(6, ge=1, le=24), db: Session = Depends(get_db), current_user: User = Depends(require_management)):
    since = datetime.utcnow() - timedelta(days=months * 30)
    rows = (
        db.query(func.date_trunc("month", Ticket.created_at).label("month"), func.count(Ticket.id))
        .filter(Ticket.created_at >= since)
        .group_by("month")
        .order_by("month")
        .all()
    )
    return [{"month": m.strftime("%Y-%m"), "count": n} for m, n in rows]


@router.get("/branch-comparison")
def branch_comparison(db: Session = Depends(get_db), current_user: User = Depends(require_management)):
    rows = (
        db.query(Branch.name, func.count(Ticket.id))
        .join(Ticket, Ticket.branch_id == Branch.id, isouter=True)
        .group_by(Branch.name)
        .all()
    )
    return [{"branch": name, "ticket_count": n} for name, n in rows]


@router.get("/department-comparison")
def department_comparison(db: Session = Depends(get_db), current_user: User = Depends(require_management)):
    rows = (
        db.query(Department.name, func.count(Ticket.id))
        .join(Ticket, Ticket.department_id == Department.id, isouter=True)
        .group_by(Department.name)
        .all()
    )
    return [{"department": name, "ticket_count": n} for name, n in rows]


# ---------------------------------------------------------------------------
# Report export
# ---------------------------------------------------------------------------
def _fetch_report_rows(db: Session):
    tickets = db.query(Ticket).order_by(Ticket.created_at.desc()).limit(1000).all()
    return [
        [
            t.ticket_number,
            t.issue_title,
            t.category.value if t.category else "",
            t.priority.value if t.priority else "",
            t.status.value,
            t.employee.full_name if t.employee else "",
            t.assigned_engineer.full_name if t.assigned_engineer else "Unassigned",
            t.created_at.strftime("%Y-%m-%d %H:%M"),
            t.closed_at.strftime("%Y-%m-%d %H:%M") if t.closed_at else "",
        ]
        for t in tickets
    ]


REPORT_HEADERS = [
    "Ticket #", "Title", "Category", "Priority", "Status",
    "Employee", "Engineer", "Created At", "Closed At",
]


@router.get("/export/excel")
def export_excel(db: Session = Depends(get_db), current_user: User = Depends(require_management)):
    wb = Workbook()
    ws = wb.active
    ws.title = "Tickets Report"
    ws.append(REPORT_HEADERS)
    for row in _fetch_report_rows(db):
        ws.append(row)

    for i, _ in enumerate(REPORT_HEADERS, start=1):
        ws.column_dimensions[chr(64 + i)].width = 20

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=resolveai_tickets_report.xlsx"},
    )


@router.get("/export/pdf")
def export_pdf(db: Session = Depends(get_db), current_user: User = Depends(require_management)):
    rows = _fetch_report_rows(db)

    pdf = FPDF(orientation="L")
    pdf.add_page()
    pdf.set_font("Helvetica", style="B", size=14)
    pdf.cell(0, 10, "ResolveAI - Ticket Report", ln=True)
    pdf.set_font("Helvetica", size=8)

    col_widths = [28, 55, 22, 20, 22, 32, 32, 32, 32]
    pdf.set_font("Helvetica", style="B", size=8)
    for header, width in zip(REPORT_HEADERS, col_widths):
        pdf.cell(width, 8, header, border=1)
    pdf.ln()

    pdf.set_font("Helvetica", size=8)
    for row in rows:
        for value, width in zip(row, col_widths):
            pdf.cell(width, 7, str(value)[:35], border=1)
        pdf.ln()

    buffer = io.BytesIO(pdf.output())
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=resolveai_tickets_report.pdf"},
    )
