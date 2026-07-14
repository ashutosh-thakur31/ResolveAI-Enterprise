"""
Pydantic v2 schemas used for request validation and response serialization.
"""
from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, EmailStr, Field, ConfigDict

from app.models.enums import (
    UserRole,
    TicketCategory,
    TicketPriority,
    TicketStatus,
    EscalationLevel,
    NotificationType,
)


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
class RegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str = Field(min_length=8)
    phone: Optional[str] = None
    role: UserRole = UserRole.EMPLOYEE
    department_id: Optional[int] = None
    branch_id: Optional[int] = None
    designation: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8)


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8)


class VerifyEmailRequest(BaseModel):
    token: str


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_code: str
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    role: UserRole
    department_id: Optional[int] = None
    branch_id: Optional[int] = None
    designation: Optional[str] = None
    is_active: bool
    is_verified: bool
    is_blocked: bool
    created_at: datetime


class UserUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    department_id: Optional[int] = None
    branch_id: Optional[int] = None
    designation: Optional[str] = None
    role: Optional[UserRole] = None


class AdminUserActionResponse(BaseModel):
    success: bool
    message: str


# ---------------------------------------------------------------------------
# Departments / Branches
# ---------------------------------------------------------------------------
class DepartmentCreate(BaseModel):
    name: str
    description: Optional[str] = None


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: Optional[str] = None


class BranchCreate(BaseModel):
    name: str
    location: Optional[str] = None


class BranchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    location: Optional[str] = None


# ---------------------------------------------------------------------------
# Engineer profile
# ---------------------------------------------------------------------------
class EngineerProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    skills: Optional[str] = None
    certifications: Optional[str] = None
    experience_years: float
    expertise_score: float
    current_workload: int
    max_capacity: int
    is_available: bool
    is_online: bool
    avg_resolution_time_hours: float
    avg_rating: float
    tickets_resolved_total: int


class EngineerProfileUpdate(BaseModel):
    skills: Optional[str] = None
    certifications: Optional[str] = None
    experience_years: Optional[float] = None
    is_available: Optional[bool] = None
    is_online: Optional[bool] = None
    max_capacity: Optional[int] = None


# ---------------------------------------------------------------------------
# Tickets
# ---------------------------------------------------------------------------
class TicketCreate(BaseModel):
    issue_title: str
    description: str
    department_id: Optional[int] = None
    branch_id: Optional[int] = None


class TicketUpdate(BaseModel):
    issue_title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TicketStatus] = None


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_number: str
    employee_id: int
    department_id: Optional[int] = None
    branch_id: Optional[int] = None
    issue_title: str
    description: str
    attachment_path: Optional[str] = None
    ocr_extracted_text: Optional[str] = None
    category: Optional[TicketCategory] = None
    priority: Optional[TicketPriority] = None
    status: TicketStatus
    ai_confidence_score: float
    ai_urgency_score: float
    estimated_resolution_hours: Optional[float] = None
    assigned_engineer_id: Optional[int] = None
    sla_deadline: Optional[datetime] = None
    escalation_level: EscalationLevel
    duplicate_of_ticket_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    closed_at: Optional[datetime] = None


class TicketAIAnalysis(BaseModel):
    category: TicketCategory
    priority: TicketPriority
    confidence_score: float
    urgency_score: float
    estimated_resolution_hours: float
    similar_ticket_ids: List[int] = []
    is_possible_duplicate: bool = False
    duplicate_ticket_id: Optional[int] = None


class TicketHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    old_status: Optional[str] = None
    new_status: Optional[str] = None
    note: Optional[str] = None
    created_at: datetime


class TicketRejectRequest(BaseModel):
    reason: str


class ChatMessageCreate(BaseModel):
    message: str


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ticket_id: int
    sender_id: int
    message: str
    created_at: datetime


class FeedbackCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = None


# ---------------------------------------------------------------------------
# Resume
# ---------------------------------------------------------------------------
class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    file_path: Optional[str] = None
    extracted_skills: Optional[str] = None
    extracted_experience_years: float
    extracted_certifications: Optional[str] = None
    extracted_department: Optional[str] = None
    extracted_designation: Optional[str] = None
    expertise_score: float
    created_at: datetime


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------
class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    type: NotificationType
    title: str
    message: str
    is_read: bool
    related_ticket_id: Optional[int] = None
    created_at: datetime


# ---------------------------------------------------------------------------
# Knowledge base / chatbot
# ---------------------------------------------------------------------------
class ChatbotQueryRequest(BaseModel):
    message: str


class ChatbotQueryResponse(BaseModel):
    suggested_solutions: List[str]
    matched_kb_ids: List[int]
    should_create_ticket: bool
    confidence: float


class KnowledgeBaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    category: Optional[TicketCategory] = None
    problem: str
    solution: str
    tags: Optional[str] = None


# ---------------------------------------------------------------------------
# Dashboard / analytics
# ---------------------------------------------------------------------------
class DashboardSummary(BaseModel):
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    closed_tickets: int
    critical_tickets: int
    sla_breached: int
    avg_resolution_hours: float


class CategoryBreakdown(BaseModel):
    category: str
    count: int


class PriorityBreakdown(BaseModel):
    priority: str
    count: int


class EngineerPerformanceOut(BaseModel):
    engineer_id: int
    full_name: str
    tickets_resolved: int
    avg_resolution_time_hours: float
    avg_rating: float
    current_workload: int
