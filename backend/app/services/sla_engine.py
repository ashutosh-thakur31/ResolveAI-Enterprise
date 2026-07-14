"""
SLA deadline calculation + the background monitor that sends SLA warnings
and drives the automatic escalation chain:

    Critical ticket breach path:
        Team Lead -> Manager -> Department Head -> Super Admin

Called periodically by an APScheduler job registered in app.main (every
2 minutes by default) so countdowns/escalations happen without any manual
trigger, as required by the spec ("Show Live Countdown", "Send reminder
notifications", "Escalate automatically").
"""
import logging
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import Ticket, User, Notification, Escalation
from app.models.enums import (
    TicketPriority,
    TicketStatus,
    EscalationLevel,
    NotificationType,
    UserRole,
)
from app.services.notification_service import notify

logger = logging.getLogger("resolveai.sla")

SLA_HOURS = {
    TicketPriority.CRITICAL: settings.SLA_CRITICAL_HOURS,
    TicketPriority.HIGH: settings.SLA_HIGH_HOURS,
    TicketPriority.MEDIUM: settings.SLA_MEDIUM_HOURS,
    TicketPriority.LOW: settings.SLA_LOW_HOURS,
}

WARNING_THRESHOLD_PCT = 0.8  # send a warning once 80% of the SLA window has elapsed

# Escalation ladder in order
ESCALATION_CHAIN = [
    EscalationLevel.TEAM_LEAD,
    EscalationLevel.MANAGER,
    EscalationLevel.DEPARTMENT_HEAD,
    EscalationLevel.SUPER_ADMIN,
]

ESCALATION_LEVEL_TO_ROLE = {
    EscalationLevel.TEAM_LEAD: UserRole.TEAM_LEAD,
    EscalationLevel.MANAGER: UserRole.MANAGER,
    EscalationLevel.DEPARTMENT_HEAD: UserRole.MANAGER,  # dept head modeled as a manager scoped to the dept
    EscalationLevel.SUPER_ADMIN: UserRole.SUPER_ADMIN,
}


def calculate_sla_deadline(priority: TicketPriority, created_at: datetime) -> datetime:
    hours = SLA_HOURS.get(priority, settings.SLA_MEDIUM_HOURS)
    return created_at + timedelta(hours=hours)


def _find_escalation_target(db: Session, ticket: Ticket, level: EscalationLevel) -> Optional[User]:
    role = ESCALATION_LEVEL_TO_ROLE[level]
    query = db.query(User).filter(User.role == role, User.is_active == True)  # noqa: E712
    if ticket.department_id:
        scoped = query.filter(User.department_id == ticket.department_id).first()
        if scoped:
            return scoped
    return query.first()


def _already_notified(db: Session, ticket_id: int, notif_type: NotificationType) -> bool:
    return (
        db.query(Notification)
        .filter(Notification.related_ticket_id == ticket_id, Notification.type == notif_type)
        .first()
        is not None
    )


def _next_escalation_level(current: EscalationLevel) -> Optional[EscalationLevel]:
    if current == EscalationLevel.NONE:
        return ESCALATION_CHAIN[0]
    try:
        idx = ESCALATION_CHAIN.index(current)
    except ValueError:
        return None
    if idx + 1 < len(ESCALATION_CHAIN):
        return ESCALATION_CHAIN[idx + 1]
    return None  # already at the top of the chain


def escalate_ticket(db: Session, ticket: Ticket, reason: str) -> Optional[Escalation]:
    next_level = _next_escalation_level(ticket.escalation_level)
    if next_level is None:
        return None  # already escalated to super admin, nothing further to do

    target_user = _find_escalation_target(db, ticket, next_level)

    escalation = Escalation(
        ticket_id=ticket.id,
        level=next_level,
        escalated_to_id=target_user.id if target_user else None,
        reason=reason,
    )
    db.add(escalation)

    ticket.escalation_level = next_level
    ticket.status = TicketStatus.ESCALATED
    db.add(ticket)
    db.commit()
    db.refresh(escalation)

    if target_user:
        notify(
            db,
            user_id=target_user.id,
            user_email=target_user.email,
            notif_type=NotificationType.TICKET_ESCALATED,
            title=f"Ticket {ticket.ticket_number} escalated to {next_level.value.replace('_', ' ').title()}",
            message=(
                f"Ticket '{ticket.issue_title}' ({ticket.priority.value if ticket.priority else 'n/a'} priority) "
                f"has breached its SLA and been escalated to you. Reason: {reason}"
            ),
            related_ticket_id=ticket.id,
        )

    return escalation


def run_sla_check(db: Session) -> dict:
    """
    Scans all open/in-progress/assigned/queued tickets and:
      - sends a one-time SLA warning notification once 80% of the window elapses
      - escalates automatically once the deadline is breached
    Returns a small summary dict (useful for logging / an admin "run now" endpoint).
    """
    now = datetime.utcnow()
    active_statuses = [
        TicketStatus.OPEN,
        TicketStatus.QUEUED,
        TicketStatus.ASSIGNED,
        TicketStatus.IN_PROGRESS,
        TicketStatus.ESCALATED,
    ]

    tickets = (
        db.query(Ticket)
        .filter(Ticket.status.in_(active_statuses), Ticket.sla_deadline.isnot(None))
        .all()
    )

    warnings_sent, escalations_triggered = 0, 0

    for ticket in tickets:
        total_window = (ticket.sla_deadline - ticket.created_at).total_seconds()
        elapsed = (now - ticket.created_at).total_seconds()
        elapsed_pct = elapsed / total_window if total_window > 0 else 1.0

        if now >= ticket.sla_deadline:
            escalate_ticket(db, ticket, reason="SLA deadline breached")
            escalations_triggered += 1
        elif elapsed_pct >= WARNING_THRESHOLD_PCT and not _already_notified(db, ticket.id, NotificationType.SLA_WARNING):
            recipient = ticket.assigned_engineer or ticket.employee
            notify(
                db,
                user_id=recipient.id,
                user_email=recipient.email,
                notif_type=NotificationType.SLA_WARNING,
                title=f"SLA warning: Ticket {ticket.ticket_number}",
                message=f"Ticket '{ticket.issue_title}' is approaching its SLA deadline ({ticket.sla_deadline}).",
                related_ticket_id=ticket.id,
            )
            warnings_sent += 1

    return {"checked": len(tickets), "warnings_sent": warnings_sent, "escalations_triggered": escalations_triggered}
