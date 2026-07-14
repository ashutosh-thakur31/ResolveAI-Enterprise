"""
Seeds a small, realistic demo dataset:
  - 5 branches, 8 departments
  - 1 super admin, 3 managers, 3 team leads, 8 engineers, 10 employees
  - a generated + AI-parsed resume for every engineer
  - 15 tickets created through the exact same AI-analysis + smart-assignment
    pipeline used by the real `/api/tickets` endpoint (not fake/pre-baked
    results), so SLA deadlines, categories, priorities and assignments all
    come from the real engine.

Run with `python -m app.seed.seed_data` (add `--wait-for-db` to retry the DB
connection a few times first — used by docker-compose on cold start before
Postgres has finished its own startup).
"""
import sys
import time
import random
import argparse

from sqlalchemy import inspect

from app.core.database import Base, engine, SessionLocal
from app.core.security import hash_password
from app.models.models import Branch, Department, User, EngineerProfile
from app.models.enums import UserRole
from app.services.code_generator import generate_employee_code
from app.services.resume_generator import generate_and_render
from app.services.resume_parser import parse_resume_text
from app.core.config import settings

DEMO_PASSWORD = "Password@123"

BRANCH_NAMES = [
    ("Head Office - Delhi", "New Delhi, India"),
    ("West Zone Office - Mumbai", "Mumbai, India"),
    ("South Zone Office - Bengaluru", "Bengaluru, India"),
    ("East Zone Office - Kolkata", "Kolkata, India"),
    ("North Zone Office - Chandigarh", "Chandigarh, India"),
]

DEPARTMENT_NAMES = [
    ("IT Infrastructure", "Networks, servers, and core infrastructure"),
    ("Software Engineering", "Product and internal application development"),
    ("Human Resources", "Employee lifecycle and HR operations"),
    ("Finance", "Accounting and financial operations"),
    ("Sales", "Field and inside sales teams"),
    ("Customer Support", "Customer-facing support operations"),
    ("Cloud & DevOps", "Cloud infrastructure and deployment pipelines"),
    ("Security & Compliance", "Information security and compliance"),
]

TICKET_SAMPLES = [
    ("WiFi disconnecting every few minutes", "My laptop's wifi keeps disconnecting every 5-10 minutes since this morning, it's affecting my work."),
    ("Cannot connect to VPN", "The company VPN client fails to connect and shows a timeout error whenever I try to work from home."),
    ("Laptop won't turn on", "My laptop completely stopped turning on this morning, no lights or fan noise at all."),
    ("Monitor flickering constantly", "My external monitor keeps flickering with horizontal lines, it's very hard to work like this."),
    ("Excel crashes on large files", "Excel crashes every time I try to open our monthly sales report which is a large file."),
    ("Outlook not syncing new emails", "I haven't received any new emails in outlook since yesterday evening, sync seems stuck."),
    ("Printer on 2nd floor jammed", "The printer near the finance desk on the 2nd floor keeps showing a paper jam error."),
    ("Suspicious phishing email received", "I got an email asking me to reset my password on a weird looking link, looks like phishing."),
    ("Account locked after failed logins", "My account got locked after a few failed login attempts, I need it unlocked urgently."),
    ("Unable to upload to OneDrive", "Files are stuck at 0% upload progress on OneDrive since this morning, sync icon just spins."),
    ("Database connection timing out", "Our internal CRM application is throwing a database connection timeout error for all users."),
    ("Application server not responding", "The internal HR portal server seems completely down, nobody in the department can access it."),
    ("Slow internet on entire floor", "The whole 3rd floor is experiencing extremely slow internet since this morning, affecting the entire team."),
    ("Need software license activation", "The new design software shows a license activation error and won't let me use any features."),
    ("Ransomware warning popup", "A ransomware warning popup appeared on my screen and I'm worried my files are at risk."),
]


def _wait_for_db(max_attempts=20, delay_seconds=3):
    from sqlalchemy.exc import OperationalError

    for attempt in range(1, max_attempts + 1):
        try:
            with engine.connect():
                print("Database connection established.")
                return
        except OperationalError as exc:
            print(f"[{attempt}/{max_attempts}] Database not ready yet ({exc.__class__.__name__}), retrying in {delay_seconds}s...")
            time.sleep(delay_seconds)
    print("Could not connect to the database after multiple attempts. Exiting.")
    sys.exit(1)


def _already_seeded(db) -> bool:
    return db.query(User).count() > 0


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        if _already_seeded(db):
            print("Users already exist — skipping seed (safe to re-run, this is idempotent).")
            return

        print("Seeding branches...")
        branches = []
        for name, location in BRANCH_NAMES:
            branch = Branch(name=name, location=location)
            db.add(branch)
            branches.append(branch)
        db.commit()

        print("Seeding departments...")
        departments = []
        for name, desc in DEPARTMENT_NAMES:
            dept = Department(name=name, description=desc)
            db.add(dept)
            departments.append(dept)
        db.commit()

        it_dept = departments[0]

        def make_user(full_name, email, role, department=None, designation=None):
            user = User(
                employee_code=generate_employee_code(db, role.value),
                full_name=full_name,
                email=email,
                hashed_password=hash_password(DEMO_PASSWORD),
                role=role,
                department_id=department.id if department else None,
                branch_id=random.choice(branches).id,
                designation=designation,
                is_active=True,
                is_verified=True,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            return user

        print("Seeding super admin...")
        make_user("System Administrator", "admin@resolveai-corp.com", UserRole.SUPER_ADMIN, it_dept, "Super Administrator")

        print("Seeding managers...")
        managers = []
        manager_names = ["Anita Sharma", "Rohit Verma", "Priya Nair"]
        for i, name in enumerate(manager_names):
            dept = departments[i % len(departments)]
            email = f"{name.lower().replace(' ', '.')}@resolveai-corp.com"
            managers.append(make_user(name, email, UserRole.MANAGER, dept, "IT Manager"))

        print("Seeding team leads...")
        team_leads = []
        lead_names = ["Karan Mehta", "Sneha Iyer", "Arjun Reddy"]
        for i, name in enumerate(lead_names):
            dept = departments[i % len(departments)]
            email = f"{name.lower().replace(' ', '.')}@resolveai-corp.com"
            team_leads.append(make_user(name, email, UserRole.TEAM_LEAD, dept, "Team Lead"))

        print("Seeding engineers (with AI-generated + AI-parsed resumes)...")
        engineer_names = [
            "Vikram Singh", "Neha Kapoor", "Aditya Rao", "Pooja Desai",
            "Rahul Joshi", "Kavya Menon", "Suresh Pillai", "Divya Bhatt",
        ]
        engineers = []
        for name in engineer_names:
            dept = departments[0] if random.random() < 0.6 else random.choice(departments)
            email = f"{name.lower().replace(' ', '.')}@resolveai-corp.com"
            user = make_user(name, email, UserRole.ENGINEER, dept, None)

            generated = generate_and_render(name, settings.UPLOAD_DIR)
            parsed = parse_resume_text(generated.text)

            profile = EngineerProfile(
                user_id=user.id,
                skills=", ".join(parsed.skills),
                certifications=", ".join(parsed.certifications),
                experience_years=parsed.experience_years,
                expertise_score=parsed.expertise_score,
                current_workload=0,
                max_capacity=random.choice([4, 5, 6]),
                is_available=True,
                is_online=random.choice([True, True, False]),
                avg_resolution_time_hours=round(random.uniform(1.5, 8), 2),
                avg_rating=round(random.uniform(3.5, 5.0), 2),
                tickets_resolved_total=random.randint(5, 80),
            )
            db.add(profile)
            db.commit()

            user.designation = parsed.designation
            db.commit()

            from app.models.models import Resume
            db.add(Resume(
                user_id=user.id,
                file_path=generated.pdf_path,
                raw_text=generated.text,
                extracted_skills=profile.skills,
                extracted_experience_years=profile.experience_years,
                extracted_certifications=profile.certifications,
                extracted_department=dept.name,
                extracted_designation=parsed.designation,
                expertise_score=profile.expertise_score,
            ))
            db.commit()

            engineers.append(user)

        print("Seeding employees...")
        employee_names = [
            "Manish Kumar", "Ritu Agarwal", "Sanjay Gupta", "Deepa Iyer",
            "Amit Trivedi", "Shalini Rao", "Nikhil Bansal", "Meera Pillai",
            "Vivek Chauhan", "Anjali Sinha",
        ]
        employees = []
        for name in employee_names:
            dept = random.choice(departments)
            email = f"{name.lower().replace(' ', '.')}@resolveai-corp.com"
            employees.append(make_user(name, email, UserRole.EMPLOYEE, dept, "Employee"))

        print("Seeding tickets through the real AI + assignment pipeline...")
        # Imported here (after users/engineers exist) to avoid any import-order issues.
        from app.api.tickets import _create_ticket_core

        for title, description in TICKET_SAMPLES:
            employee = random.choice(employees)
            try:
                _create_ticket_core(
                    db=db,
                    current_user=employee,
                    issue_title=title,
                    description=description,
                    department_id=employee.department_id,
                    branch_id=employee.branch_id,
                    attachment_path=None,
                )
            except Exception as exc:  # keep seeding resilient — log and continue
                print(f"  (!) Skipped a ticket due to error: {exc}")

        print("\nSeed complete.")
        print(f"  Super admin login: admin@resolveai-corp.com / {DEMO_PASSWORD}")
        print(f"  Sample engineer login: {engineers[0].email} / {DEMO_PASSWORD}")
        print(f"  Sample employee login: {employees[0].email} / {DEMO_PASSWORD}")

    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--wait-for-db", action="store_true")
    args = parser.parse_args()

    if args.wait_for_db:
        _wait_for_db()

    seed()
