"""
Shared pytest fixtures.

Uses a throwaway SQLite file per test session (set via env var before the
app is imported, since `app.core.config.settings` reads the DB URL once at
import time). This keeps the test suite fast and independent of a running
Postgres instance, while the actual app code path is identical to production
(only the DB driver differs).
"""
import os
import sys

TEST_DB_PATH = os.path.join(os.path.dirname(__file__), "test_suite.db")
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest"
os.environ["UPLOAD_DIR"] = os.path.join(os.path.dirname(__file__), "test_uploads")

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, engine, SessionLocal


@pytest.fixture(scope="session", autouse=True)
def _clean_db():
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)
    Base.metadata.create_all(bind=engine)
    yield
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)


@pytest.fixture()
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="session")
def client():
    from app.main import app
    with TestClient(app) as c:
        yield c


def register_and_login(client, email, password="Password@123", role="employee", full_name="Test User"):
    client.post("/api/auth/register", json={
        "full_name": full_name, "email": email, "password": password, "role": role,
    })
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    return resp.json()["access_token"]


def auth_headers(token: str):
    return {"Authorization": f"Bearer {token}"}


def create_user_direct(db_session, email, role="employee", full_name="Direct User", password="Password@123"):
    """Creates a user straight in the DB, bypassing the rate-limited /register
    endpoint — used for test setup so test suites don't trip the login
    rate limiter by registering many accounts through the API."""
    from app.models.models import User, EngineerProfile
    from app.core.security import hash_password
    from app.services.code_generator import generate_employee_code

    user = User(
        employee_code=generate_employee_code(db_session, role),
        full_name=full_name,
        email=email,
        hashed_password=hash_password(password),
        role=role,
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    if role == "engineer":
        db_session.add(EngineerProfile(
            user_id=user.id,
            skills="networking, cisco, firewall, dns",
            is_available=True,
            max_capacity=5,
            current_workload=0,
            avg_rating=4.5,
        ))
        db_session.commit()

    return user


def login_direct(client, email, password="Password@123"):
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    return resp.json()["access_token"]
