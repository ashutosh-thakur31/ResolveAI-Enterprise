"""Unit tests for app.services.sla_engine."""
from datetime import datetime, timedelta

from app.services.sla_engine import calculate_sla_deadline, _next_escalation_level
from app.models.enums import TicketPriority, EscalationLevel
from app.core.config import settings


def test_sla_deadline_matches_configured_hours():
    created = datetime(2026, 1, 1, 10, 0, 0)
    deadline = calculate_sla_deadline(TicketPriority.CRITICAL, created)
    assert deadline == created + timedelta(hours=settings.SLA_CRITICAL_HOURS)


def test_sla_deadline_ordering_by_priority():
    created = datetime(2026, 1, 1, 10, 0, 0)
    critical = calculate_sla_deadline(TicketPriority.CRITICAL, created)
    high = calculate_sla_deadline(TicketPriority.HIGH, created)
    medium = calculate_sla_deadline(TicketPriority.MEDIUM, created)
    low = calculate_sla_deadline(TicketPriority.LOW, created)
    assert critical < high < medium < low


def test_escalation_chain_progresses_in_order():
    assert _next_escalation_level(EscalationLevel.NONE) == EscalationLevel.TEAM_LEAD
    assert _next_escalation_level(EscalationLevel.TEAM_LEAD) == EscalationLevel.MANAGER
    assert _next_escalation_level(EscalationLevel.MANAGER) == EscalationLevel.DEPARTMENT_HEAD
    assert _next_escalation_level(EscalationLevel.DEPARTMENT_HEAD) == EscalationLevel.SUPER_ADMIN


def test_escalation_chain_stops_at_super_admin():
    assert _next_escalation_level(EscalationLevel.SUPER_ADMIN) is None
