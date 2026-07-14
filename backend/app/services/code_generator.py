"""Small helpers for generating human-readable unique identifiers."""
import random
import string
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.models import User, Ticket

ROLE_PREFIX = {
    "super_admin": "ADM",
    "manager": "MGR",
    "team_lead": "LEAD",
    "engineer": "ENG",
    "employee": "EMP",
}


def generate_employee_code(db: Session, role: str) -> str:
    prefix = ROLE_PREFIX.get(role, "EMP")
    while True:
        candidate = f"{prefix}-{random.randint(1000, 9999)}"
        if not db.query(User).filter(User.employee_code == candidate).first():
            return candidate


def generate_ticket_number(db: Session) -> str:
    today = datetime.utcnow().strftime("%Y%m%d")
    while True:
        suffix = "".join(random.choices(string.digits, k=4))
        candidate = f"TKT-{today}-{suffix}"
        if not db.query(Ticket).filter(Ticket.ticket_number == candidate).first():
            return candidate
