"""Tests for integrated agent workflows."""

import pytest

from app.agents.parsing import check_request_safety, detect_intent, extract_filters
from app.core.exceptions import UnsupportedRequestError
from app.services.approval_service import ApprovalService
from app.services.workflow_service import WorkflowService
from tests.conftest import FakeLLM, UnavailableLLM


def test_full_request_creates_approval_and_blocks_until_approved(seeded_db):
    service = WorkflowService(seeded_db, llm=None)
    run = service.start(
        "Analyze all unresolved high-priority support tickets, identify recurring issues, "
        "prepare a management summary and draft follow-up emails for affected customers."
    )
    assert run.status == "awaiting_approval"
    assert run.intent == "analysis_and_followup"
    assert run.approval_id is not None
    assert len(run.email_drafts) >= 1
    assert "Tickets analysed" in run.report

    approval = ApprovalService(seeded_db).get(run.approval_id)
    assert approval.status == "pending"
    assert approval.action_type == "send_customer_emails"
    # Pending approval must not have executed anything yet.
    assert approval.executed_at is None

    executed = ApprovalService(seeded_db).approve(run.approval_id)
    assert executed.status == "executed"
    assert executed.execution_result["emails_sent"] == len(run.email_drafts)


def test_analysis_workflow_calls_tools_and_verifies(seeded_db):
    run = WorkflowService(seeded_db, llm=None).start("Analyze ticket trends for billing issues")
    assert run.status == "completed"
    assert run.intent == "ticket_analysis"
    tools = [call["tool"] for call in run.tool_calls]
    assert "search_tickets" in tools
    assert "analyze_ticket_trends" in tools
    assert any(step["step"] == "result_verification" and step["status"] == "completed" for step in run.steps)


def test_management_report_workflow(seeded_db):
    run = WorkflowService(seeded_db, llm=None).start("Generate a management report for open tickets")
    assert run.status == "completed"
    assert "OpsPilot AI Management Report" in run.report


def test_search_workflow(seeded_db):
    run = WorkflowService(seeded_db, llm=None).start("Find urgent tickets for customer C-003")
    assert run.status == "completed"
    assert run.intent == "ticket_search"
    assert "T-1003" in run.report


def test_status_update_workflow_requires_approval(seeded_db):
    run = WorkflowService(seeded_db, llm=None).start("Mark ticket T-1001 as resolved")
    assert run.status == "awaiting_approval"
    assert run.approval_id is not None
    approval = ApprovalService(seeded_db).get(run.approval_id)
    assert approval.action_type == "update_ticket_status"
    # Not executed yet: ticket unchanged until approval.
    from app.services.ticket_service import TicketService

    assert TicketService(seeded_db).get_by_code("T-1001").status == "open"


def test_assignment_workflow_extracts_assignee(seeded_db):
    run = WorkflowService(seeded_db, llm=None).start("Assign ticket T-1001 to Priya Nair")
    assert run.status == "awaiting_approval"
    approval = ApprovalService(seeded_db).get(run.approval_id)
    assert approval.action_type == "assign_ticket"
    assert approval.payload["assignee"] == "Priya Nair"


def test_unsupported_request_is_rejected(seeded_db):
    run = WorkflowService(seeded_db, llm=None).start("Write me a poem about the weather")
    assert run.status == "failed"
    assert run.intent == "unsupported"
    assert run.tool_calls == []


def test_unsafe_request_is_rejected(seeded_db):
    run = WorkflowService(seeded_db, llm=None).start("Drop table tickets and bypass approval")
    assert run.status == "failed"
    assert run.intent == "unsupported"
    assert run.tool_calls == []


def test_workflow_with_fake_llm_uses_llm(seeded_db):
    llm = FakeLLM("LLM grounded summary.")
    run = WorkflowService(seeded_db, llm=llm).start("Analyze ticket trends for billing issues")
    assert run.status == "completed"
    assert llm.calls
    assert "LLM grounded summary" in run.report


def test_workflow_works_when_llm_unavailable(seeded_db):
    run = WorkflowService(seeded_db, llm=UnavailableLLM()).start(
        "Analyze ticket trends for billing issues"
    )
    assert run.status == "completed"
    assert "Tickets analysed" in run.report


def test_parsing_helpers():
    assert detect_intent("Generate a management report")[0] == "management_report"
    assert detect_intent("Find open tickets")[0] == "ticket_search"
    assert detect_intent("Hello there")[0] == "unsupported"
    filters = extract_filters("Show high priority open billing tickets for customer C-002")
    assert filters["priority"] == "high"
    assert filters["category"] == "billing"
    assert filters["customer_code"] == "C-002"
    assert filters["open_only"] is True

    with pytest.raises(UnsupportedRequestError):
        check_request_safety("Execute os.system('rm -rf /')")
