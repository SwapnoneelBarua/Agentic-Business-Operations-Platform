"""Tests for human approval safeguards."""

import pytest

from app.core.exceptions import ApprovalError
from app.services.approval_service import ApprovalService
from app.services.ticket_service import TicketService


def _make_approval(db, action_type="send_customer_emails", payload=None):
    return ApprovalService(db).create(
        run_id="run-guard",
        action_type=action_type,
        title="Test action",
        description="Guard test",
        payload=payload or {"emails": [{"to": "alice@example.com", "subject": "s", "body": "b"}]},
        preview="preview",
    )


def test_pending_action_cannot_execute(seeded_db):
    approval = _make_approval(seeded_db)
    with pytest.raises(ApprovalError):
        ApprovalService(seeded_db).execute(approval)
    assert approval.executed_at is None


def test_rejected_email_action_cannot_execute(seeded_db):
    service = ApprovalService(seeded_db)
    approval = _make_approval(seeded_db)
    service.reject(approval.id, note="declined")
    with pytest.raises(ApprovalError):
        service.execute(service.get(approval.id))
    assert service.get(approval.id).execution_result == {}


def test_rejected_status_change_does_not_modify_ticket(seeded_db):
    service = ApprovalService(seeded_db)
    approval = _make_approval(
        seeded_db,
        action_type="update_ticket_status",
        payload={"ticket_code": "T-1001", "status": "closed"},
    )
    service.reject(approval.id)
    with pytest.raises(ApprovalError):
        service.execute(service.get(approval.id))
    assert TicketService(seeded_db).get_by_code("T-1001").status == "open"


def test_unsupported_action_type_rejected(seeded_db):
    with pytest.raises(ApprovalError):
        _make_approval(seeded_db, action_type="run_shell_command", payload={"cmd": "rm -rf /"})


def test_audit_trail_records_decisions(seeded_db):
    from app.db.repositories import AuditRepository

    service = ApprovalService(seeded_db)
    approval = _make_approval(seeded_db)
    service.reject(approval.id, note="not needed")
    events = [r.event_type for r in AuditRepository(seeded_db).list(run_id="run-guard")]
    assert "approval_requested" in events
    assert "approval_rejected" in events
    assert "action_executed" not in events
