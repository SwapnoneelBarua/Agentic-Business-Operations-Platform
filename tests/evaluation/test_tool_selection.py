"""Tests for agent tool selection."""

from app.agents.parsing import detect_intent
from app.services.workflow_service import WorkflowService


def test_tool_selection_for_analysis(seeded_db):
    run = WorkflowService(seeded_db, llm=None).start("Analyze recurring ticket trends")
    tools = [c["tool"] for c in run.tool_calls]
    assert tools == ["search_tickets", "analyze_ticket_trends"]


def test_tool_selection_for_report(seeded_db):
    run = WorkflowService(seeded_db, llm=None).start("Prepare a management report")
    tools = [c["tool"] for c in run.tool_calls]
    assert "generate_report" in tools


def test_tool_selection_for_followup(seeded_db):
    run = WorkflowService(seeded_db, llm=None).start(
        "Analyze unresolved high-priority tickets and draft follow-up emails"
    )
    tools = [c["tool"] for c in run.tool_calls]
    assert tools[0] == "search_tickets"
    assert "draft_email" in tools


def test_intent_detection_matrix():
    cases = {
        "Find tickets for C-001": "ticket_search",
        "Analyze ticket trends": "ticket_analysis",
        "Generate a report": "management_report",
        "Draft a follow-up email for T-1001": "customer_followup",
        "Mark ticket T-1001 as closed": "ticket_status_update",
        "Assign ticket T-1001 to Alex": "ticket_assignment",
    }
    for text, expected in cases.items():
        assert detect_intent(text)[0] == expected, text
