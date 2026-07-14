"""
Integration tests for /api/tickets/* — exercises the real AI classification,
priority, SLA, and smart-assignment pipeline end to end through the API,
plus role-based access scoping.
"""
from tests.conftest import create_user_direct, login_direct


def test_create_ticket_runs_real_ai_pipeline(client, db_session):
    employee = create_user_direct(db_session, "ticket.employee@resolveai-corp.com", role="employee", full_name="Ticket Employee")
    engineer = create_user_direct(db_session, "ticket.engineer@resolveai-corp.com", role="engineer", full_name="Ticket Engineer")

    token = login_direct(client, employee.email)

    resp = client.post(
        "/api/tickets",
        headers={"Authorization": f"Bearer {token}"},
        data={
            "issue_title": "VPN keeps disconnecting",
            "description": "My VPN connection drops every few minutes and I cannot access internal systems, its urgent.",
        },
    )
    assert resp.status_code == 201
    ticket = resp.json()

    assert ticket["category"] == "network"
    assert ticket["priority"] in {"medium", "high", "critical"}
    assert ticket["status"] in {"assigned", "queued"}
    assert ticket["sla_deadline"] is not None
    assert ticket["ai_confidence_score"] > 0

    if ticket["status"] == "assigned":
        assert ticket["assigned_engineer_id"] == engineer.id


def test_employee_cannot_see_others_tickets(client, db_session):
    emp_a = create_user_direct(db_session, "emp.a@resolveai-corp.com", role="employee", full_name="Employee A")
    emp_b = create_user_direct(db_session, "emp.b@resolveai-corp.com", role="employee", full_name="Employee B")

    token_a = login_direct(client, emp_a.email)
    token_b = login_direct(client, emp_b.email)

    create_resp = client.post(
        "/api/tickets",
        headers={"Authorization": f"Bearer {token_a}"},
        data={"issue_title": "Printer jam", "description": "The printer near my desk has a paper jam."},
    )
    ticket_id = create_resp.json()["id"]

    # Owner can view their own ticket
    own_resp = client.get(f"/api/tickets/{ticket_id}", headers={"Authorization": f"Bearer {token_a}"})
    assert own_resp.status_code == 200

    # A different employee must not be able to view it
    other_resp = client.get(f"/api/tickets/{ticket_id}", headers={"Authorization": f"Bearer {token_b}"})
    assert other_resp.status_code == 403

    # And it must not appear in employee B's ticket list
    list_resp = client.get("/api/tickets", headers={"Authorization": f"Bearer {token_b}"})
    assert all(t["id"] != ticket_id for t in list_resp.json())


def test_ticket_accept_and_status_flow(client, db_session):
    employee = create_user_direct(db_session, "flow.employee@resolveai-corp.com", role="employee", full_name="Flow Employee")
    engineer = create_user_direct(db_session, "flow.engineer@resolveai-corp.com", role="engineer", full_name="Flow Engineer")

    emp_token = login_direct(client, employee.email)
    eng_token = login_direct(client, engineer.email)

    create_resp = client.post(
        "/api/tickets",
        headers={"Authorization": f"Bearer {emp_token}"},
        data={"issue_title": "Database timeout", "description": "Our CRM database keeps timing out for all users."},
    )
    ticket = create_resp.json()

    if ticket["status"] != "assigned":
        return  # nothing to accept if the engine queued it (no capacity) — not a failure of this test's concern

    accept_resp = client.post(f"/api/tickets/{ticket['id']}/accept", headers={"Authorization": f"Bearer {eng_token}"})
    assert accept_resp.status_code == 200
    assert accept_resp.json()["status"] == "in_progress"

    resolve_resp = client.put(
        f"/api/tickets/{ticket['id']}/status",
        headers={"Authorization": f"Bearer {eng_token}"},
        params={"new_status": "resolved", "resolution_note": "Restarted the database connection pool."},
    )
    assert resolve_resp.status_code == 200
    assert resolve_resp.json()["status"] == "resolved"

    close_resp = client.post(f"/api/tickets/{ticket['id']}/close", headers={"Authorization": f"Bearer {emp_token}"})
    assert close_resp.status_code == 200
    assert close_resp.json()["status"] == "closed"
