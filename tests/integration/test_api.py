from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ticket_endpoints(api_client):
    response = api_client.get("/api/v1/tickets")
    assert response.status_code == 200
    assert len(response.json()) == 5

    filtered = api_client.get("/api/v1/tickets", params={"priority": "high"})
    assert {t["ticket_code"] for t in filtered.json()} == {"T-1001", "T-1002"}

    stats = api_client.get("/api/v1/tickets/stats")
    assert stats.status_code == 200
    assert stats.json()["total"] == 5

    detail = api_client.get("/api/v1/tickets/1")
    assert detail.status_code == 200
    assert detail.json()["customer"]["customer_code"] == "C-001"

    missing = api_client.get("/api/v1/tickets/999")
    assert missing.status_code == 404
    assert missing.json()["error"] == "not_found"


def test_customer_endpoints(api_client):
    customers = api_client.get("/api/v1/customers")
    assert customers.status_code == 200
    assert len(customers.json()) == 3
    tickets = api_client.get("/api/v1/customers/1/tickets")
    assert tickets.status_code == 200
    assert len(tickets.json()) == 2
    assert api_client.get("/api/v1/customers/999").status_code == 404


def test_report_endpoints(api_client):
    analysis = api_client.get("/api/v1/reports/analysis")
    assert analysis.status_code == 200
    assert analysis.json()["ticket_count"] == 5

    md = api_client.post("/api/v1/reports/generate", json={"format": "markdown"})
    assert md.status_code == 200
    assert "OpsPilot AI Management Report" in md.json()["content"]

    csv_report = api_client.get("/api/v1/reports/generate", params={"format": "csv"})
    assert csv_report.status_code == 200
    assert csv_report.json()["filename"] == "opspilot_report.csv"


def test_workflow_and_approval_endpoints(api_client):
    response = api_client.post(
        "/api/v1/workflows",
        json={
            "request": "Analyze unresolved high-priority tickets and draft follow-up emails for affected customers"
        },
    )
    assert response.status_code == 200
    run = response.json()
    assert run["status"] == "awaiting_approval"
    approval_id = run["approval_id"]

    pending = api_client.get("/api/v1/approvals", params={"status": "pending"})
    assert any(a["id"] == approval_id for a in pending.json())

    approved = api_client.post(f"/api/v1/approvals/{approval_id}/approve", json={"note": "ok"})
    assert approved.status_code == 200
    assert approved.json()["status"] == "executed"

    again = api_client.post(f"/api/v1/approvals/{approval_id}/reject", json={"note": "late"})
    assert again.status_code == 409

    workflows = api_client.get("/api/v1/workflows")
    assert any(w["run_id"] == run["run_id"] for w in workflows.json())


def test_rejected_approval_cannot_execute_via_api(api_client):
    response = api_client.post(
        "/api/v1/workflows", json={"request": "Mark ticket T-1001 as resolved"}
    )
    approval_id = response.json()["approval_id"]
    rejected = api_client.post(f"/api/v1/approvals/{approval_id}/reject", json={"note": "no"})
    assert rejected.json()["status"] == "rejected"
    approve = api_client.post(f"/api/v1/approvals/{approval_id}/approve", json={})
    assert approve.status_code == 409


def test_validation_errors(api_client):
    response = api_client.post("/api/v1/workflows", json={"request": "x"})
    assert response.status_code == 422
    bad_report = api_client.post("/api/v1/reports/generate", json={"format": "pdf"})
    assert bad_report.status_code == 422
