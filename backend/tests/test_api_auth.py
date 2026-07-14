"""Integration tests for /api/auth/* using a real (SQLite-backed) FastAPI app."""


def test_register_login_and_me_flow(client):
    register_resp = client.post("/api/auth/register", json={
        "full_name": "Alice Employee",
        "email": "alice.auth.test@resolveai-corp.com",
        "password": "Password@123",
        "role": "employee",
    })
    assert register_resp.status_code == 201
    body = register_resp.json()
    assert body["email"] == "alice.auth.test@resolveai-corp.com"
    assert body["is_verified"] is False

    login_resp = client.post("/api/auth/login", json={
        "email": "alice.auth.test@resolveai-corp.com",
        "password": "Password@123",
    })
    assert login_resp.status_code == 200
    tokens = login_resp.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens

    me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "alice.auth.test@resolveai-corp.com"


def test_login_with_wrong_password_fails(client):
    resp = client.post("/api/auth/login", json={
        "email": "alice.auth.test@resolveai-corp.com",
        "password": "WrongPassword123",
    })
    assert resp.status_code == 401


def test_me_requires_authentication(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401


def test_duplicate_registration_rejected(client):
    resp = client.post("/api/auth/register", json={
        "full_name": "Alice Duplicate",
        "email": "alice.auth.test@resolveai-corp.com",
        "password": "Password@123",
        "role": "employee",
    })
    assert resp.status_code == 400
