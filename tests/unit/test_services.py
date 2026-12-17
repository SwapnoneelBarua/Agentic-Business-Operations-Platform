"""Tests for business services."""

import pytest

from app.core.exceptions import ApprovalError
from app.services.approval_service import ApprovalService
from app.services.report_service import ReportService
from app.services.ticket_service import TicketService


def test_ticket_service_stats(seeded_db):
    stats = TicketService(seeded_db).stats()
    assert stats["total"] == 5
    assert stats["open"] == 4
    assert stats["resolved"] == 1
    assert stats["high_priority_open"] == 3
    assert stats["by_category"]["billing"] == 3


def test_ticket_service_update_records_audit(seeded_db):
    service = TicketService(seeded_db)
    ticket = service.get_by_code("T-1001")
    updated = service.update(ticket, status="resolved", resolution_summary="Refund issued.", actor="tester")
    assert updated.status == "resolved"
    assert updated.resolved_at is not None
    assert updated.resolution_summary == "Refund issued."


def test_report_service(seeded_db):
    service = ReportService(seeded_db)
    md = service.generate(fmt="markdown", open_only=True)
    assert md["filename"] == "opspilot_report.md"
    assert md["ticket_count"] == 4
    csv_out = service.generate(fmt="csv")
    assert csv_out["filename"] == "opspilot_report.csv"
    analysis = service.analysis()
    assert analysis["ticket_count"] == 5


def test_approval_approve_and_execute(seeded_db):
    service = ApprovalService(seeded_db)
    approval = service.create(
        run_id="run-1",
        action_type="send_customer_emails",
        title="Send email",
        description="Test",
        payload={
            "emails": [
                {
                    "to": "alice@example.com",
                    "subject": "Update",
                    "body": "Hello",
                    "ticket_code": "T-1001",
                    "customer_code": "C-001",
                }
            ]
        },
        preview="preview",
    )
    assert approval.status == "pending"
    result = service.approve(approval.id, note="ok")
    assert result.status == "executed"
    assert result.execution_result["emails_sent"] == 1
    assert result.execution_result["provider"] == "simulated"


def test_approval_reject_prevents_execution(seeded_db):
    service = ApprovalService(seeded_db)
    approval = service.create(
        run_id="run-2",
        action_type="send_customer_emails",
        title="Send email",
        description="Test",
        payload={"emails": [{"to": "alice@example.com", "subject": "x", "body": "y"}]},
        preview="preview",
    )
    rejected = service.reject(approval.id, note="no")
    assert rejected.status == "rejected"
    assert rejected.executed_at is None
    with pytest.raises(ApprovalError):
        service.execute(rejected)
    assert service.get(approval.id).execution_result == {}
    with pytest.raises(ApprovalError):
        service.approve(approval.id)


def test_approval_cannot_be_decided_twice(seeded_db):
    service = ApprovalService(seeded_db)
    approval = service.create(
        run_id="run-3",
        action_type="update_ticket_status",
        title="Close",
        description="Test",
        payload={"ticket_code": "T-1001", "status": "closed"},
        preview="preview",
    )
    executed = service.approve(approval.id)
    assert executed.status == "executed"
    with pytest.raises(ApprovalError):
        service.reject(approval.id)


def test_ticket_status_approval_executes_change(seeded_db):
    service = ApprovalService(seeded_db)
    approval = service.create(
        run_id="run-4",
        action_type="update_ticket_status",
        title="Resolve T-1001",
        description="Test",
        payload={"ticket_code": "T-1001", "status": "resolved"},
        preview="preview",
    )
    result = service.approve(approval.id)
    assert result.status == "executed"
    ticket = TicketService(seeded_db).get_by_code("T-1001")
    assert ticket.status == "resolved"
