"""
SQLAlchemy ORM models for ResolveAI.

Schema overview
---------------
users              -> all human accounts (all 5 roles live in one table, differentiated by `role`)
departments        -> org departments (IT, HR, Finance, ...)
branches            -> physical/office locations
engineer_profiles   -> extra data specific to engineers (skills, workload, rating, availability)
resumes             -> uploaded/generated resumes + AI-extracted structured data
tickets             -> the core support ticket entity
ticket_history      -> append-only audit trail of status changes on a ticket
assignments         -> record of every engineer a ticket was offered/assigned to
performance         -> rolling per-engineer performance snapshots
chat_messages       -> ticket-scoped chat between employee and engineer
notifications       -> in-app + email notification log
knowledge_base      -> searchable solved-issue articles used for chatbot + recommendations
audit_logs          -> admin/system action trail
feedback            -> employee satisfaction rating per closed ticket
sla_rules           -> configurable SLA hours per priority
escalations         -> record of each escalation hop for a ticket
settings            -> generic system key/value configuration
"""
from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    Enum as SAEnum,
)
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.enums import (
    UserRole,
    TicketCategory,
    TicketPriority,
    TicketStatus,
    EscalationLevel,
    NotificationType,
)


class Branch(Base):
    __tablename__ = "branches"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), unique=True, nullable=False)
    location = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    users = relationship("User", back_populates="branch")
    tickets = relationship("Ticket", back_populates="branch")


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), unique=True, nullable=False)
    description = Column(String(255), nullable=True)
    department_head_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    users = relationship("User", back_populates="department", foreign_keys="User.department_id")
    tickets = relationship("Ticket", back_populates="department")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    employee_code = Column(String(20), unique=True, nullable=False, index=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    phone = Column(String(20), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(SAEnum(UserRole), nullable=False, default=UserRole.EMPLOYEE)

    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True)
    designation = Column(String(120), nullable=True)

    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    is_blocked = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    department = relationship("Department", back_populates="users", foreign_keys=[department_id])
    branch = relationship("Branch", back_populates="users")
    engineer_profile = relationship("EngineerProfile", back_populates="user", uselist=False)
    resumes = relationship("Resume", back_populates="user")

    tickets_raised = relationship("Ticket", back_populates="employee", foreign_keys="Ticket.employee_id")
    tickets_assigned = relationship("Ticket", back_populates="assigned_engineer", foreign_keys="Ticket.assigned_engineer_id")

    notifications = relationship("Notification", back_populates="user")


class EngineerProfile(Base):
    """1:1 extension of `users` holding engineer-specific attributes used by the assignment engine."""
    __tablename__ = "engineer_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)

    skills = Column(Text, nullable=True)  # comma-separated skill tags, e.g. "network,linux,firewall"
    certifications = Column(Text, nullable=True)
    experience_years = Column(Float, default=0)
    expertise_score = Column(Float, default=0)  # 0-100, derived from resume + performance

    current_workload = Column(Integer, default=0)  # count of open/in-progress tickets
    max_capacity = Column(Integer, default=5)
    is_available = Column(Boolean, default=True)
    is_online = Column(Boolean, default=False)

    avg_resolution_time_hours = Column(Float, default=0)
    avg_rating = Column(Float, default=0)
    tickets_resolved_total = Column(Integer, default=0)

    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="engineer_profile")


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    file_path = Column(String(500), nullable=True)
    raw_text = Column(Text, nullable=True)

    extracted_skills = Column(Text, nullable=True)
    extracted_experience_years = Column(Float, default=0)
    extracted_certifications = Column(Text, nullable=True)
    extracted_department = Column(String(120), nullable=True)
    extracted_designation = Column(String(120), nullable=True)
    expertise_score = Column(Float, default=0)

    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="resumes")


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    ticket_number = Column(String(30), unique=True, nullable=False, index=True)

    employee_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    branch_id = Column(Integer, ForeignKey("branches.id"), nullable=True)

    issue_title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)

    attachment_path = Column(String(500), nullable=True)
    ocr_extracted_text = Column(Text, nullable=True)

    category = Column(SAEnum(TicketCategory), nullable=True)
    priority = Column(SAEnum(TicketPriority), nullable=True)
    status = Column(SAEnum(TicketStatus), nullable=False, default=TicketStatus.OPEN)

    ai_confidence_score = Column(Float, default=0)
    ai_urgency_score = Column(Float, default=0)
    estimated_resolution_hours = Column(Float, nullable=True)

    assigned_engineer_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    sla_deadline = Column(DateTime, nullable=True)
    escalation_level = Column(SAEnum(EscalationLevel), default=EscalationLevel.NONE)

    duplicate_of_ticket_id = Column(Integer, ForeignKey("tickets.id"), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    closed_at = Column(DateTime, nullable=True)

    employee = relationship("User", back_populates="tickets_raised", foreign_keys=[employee_id])
    assigned_engineer = relationship("User", back_populates="tickets_assigned", foreign_keys=[assigned_engineer_id])
    department = relationship("Department", back_populates="tickets")
    branch = relationship("Branch", back_populates="tickets")

    history = relationship("TicketHistory", back_populates="ticket", cascade="all, delete-orphan")
    assignments = relationship("Assignment", back_populates="ticket", cascade="all, delete-orphan")
    chat_messages = relationship("ChatMessage", back_populates="ticket", cascade="all, delete-orphan")
    feedback = relationship("Feedback", back_populates="ticket", uselist=False)
    escalations = relationship("Escalation", back_populates="ticket", cascade="all, delete-orphan")


class TicketHistory(Base):
    __tablename__ = "ticket_history"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"), nullable=False)
    changed_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    old_status = Column(String(30), nullable=True)
    new_status = Column(String(30), nullable=True)
    note = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    ticket = relationship("Ticket", back_populates="history")


class Assignment(Base):
    __tablename__ = "assignments"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"), nullable=False)
    engineer_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    match_score = Column(Float, default=0)
    accepted = Column(Boolean, nullable=True)  # None = pending, True/False = decided
    rejection_reason = Column(String(255), nullable=True)

    assigned_at = Column(DateTime, default=datetime.utcnow)
    decided_at = Column(DateTime, nullable=True)

    ticket = relationship("Ticket", back_populates="assignments")


class Performance(Base):
    __tablename__ = "performance"

    id = Column(Integer, primary_key=True, index=True)
    engineer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    period = Column(String(20), nullable=False)  # e.g. "2026-07"

    tickets_resolved = Column(Integer, default=0)
    avg_resolution_time_hours = Column(Float, default=0)
    avg_rating = Column(Float, default=0)
    sla_breaches = Column(Integer, default=0)

    created_at = Column(DateTime, default=datetime.utcnow)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"), nullable=False)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    message = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    ticket = relationship("Ticket", back_populates="chat_messages")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    type = Column(SAEnum(NotificationType), nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    related_ticket_id = Column(Integer, ForeignKey("tickets.id"), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="notifications")


class KnowledgeBase(Base):
    __tablename__ = "knowledge_base"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    category = Column(SAEnum(TicketCategory), nullable=True)
    problem = Column(Text, nullable=False)
    solution = Column(Text, nullable=False)
    tags = Column(String(500), nullable=True)
    source_ticket_id = Column(Integer, ForeignKey("tickets.id"), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String(120), nullable=False)
    entity = Column(String(120), nullable=True)
    entity_id = Column(Integer, nullable=True)
    details = Column(Text, nullable=True)
    ip_address = Column(String(45), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"), unique=True, nullable=False)
    employee_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    rating = Column(Integer, nullable=False)  # 1-5
    comment = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    ticket = relationship("Ticket", back_populates="feedback")


class SLARule(Base):
    __tablename__ = "sla_rules"

    id = Column(Integer, primary_key=True, index=True)
    priority = Column(SAEnum(TicketPriority), unique=True, nullable=False)
    resolution_hours = Column(Float, nullable=False)
    warning_threshold_pct = Column(Float, default=0.8)  # send warning at 80% of SLA elapsed


class Escalation(Base):
    __tablename__ = "escalations"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"), nullable=False)
    level = Column(SAEnum(EscalationLevel), nullable=False)
    escalated_to_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reason = Column(String(255), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    ticket = relationship("Ticket", back_populates="escalations")


class Setting(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(120), unique=True, nullable=False)
    value = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
