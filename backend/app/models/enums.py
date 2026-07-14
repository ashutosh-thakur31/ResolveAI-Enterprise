"""
Centralized enums used across the database models, schemas, and AI engine.
Keeping these in one place avoids drift between DB constraints and business logic.
"""
import enum


class UserRole(str, enum.Enum):
    SUPER_ADMIN = "super_admin"
    MANAGER = "manager"
    TEAM_LEAD = "team_lead"
    ENGINEER = "engineer"
    EMPLOYEE = "employee"


class TicketCategory(str, enum.Enum):
    NETWORK = "network"
    HARDWARE = "hardware"
    SOFTWARE = "software"
    PRINTER = "printer"
    SECURITY = "security"
    EMAIL = "email"
    CLOUD = "cloud"
    DATABASE = "database"
    SERVER = "server"


class TicketPriority(str, enum.Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TicketStatus(str, enum.Enum):
    OPEN = "open"
    QUEUED = "queued"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"
    ESCALATED = "escalated"
    REJECTED = "rejected"


class EscalationLevel(str, enum.Enum):
    NONE = "none"
    TEAM_LEAD = "team_lead"
    MANAGER = "manager"
    DEPARTMENT_HEAD = "department_head"
    SUPER_ADMIN = "super_admin"


class NotificationType(str, enum.Enum):
    TICKET_CREATED = "ticket_created"
    TICKET_ASSIGNED = "ticket_assigned"
    TICKET_CLOSED = "ticket_closed"
    TICKET_ESCALATED = "ticket_escalated"
    SLA_WARNING = "sla_warning"
    SLA_BREACH = "sla_breach"
    PASSWORD_RESET = "password_reset"
    ACCOUNT_CREATED = "account_created"
    CHAT_MESSAGE = "chat_message"
