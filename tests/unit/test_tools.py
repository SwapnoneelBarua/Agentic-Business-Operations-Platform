"""Tests for agent business tools."""

import pytest

from app.core.exceptions import NotFoundError, ToolExecutionError
from app.tools.analytics_tools import AnalyzeTicketTrendsTool
from app.tools.customer_tools import GetCustomerTool
from app.tools.email_tools import DraftEmailTool
from app.tools.registry import ToolRegistry
from app.tools.report_tools import GenerateReportTool
from app.tools.ticket_tools import (
    GetTicketDetailsTool,
    SearchTicketsInput,
    SearchTicketsTool,
)


def test_search_tickets_filters(seeded_db):
    tool = SearchTicketsTool(seeded_db)
    result = tool.run(SearchTicketsInput(priority="high"))
    assert result["count"] == 2
    assert {t["ticket_code"] for t in result["tickets"]} == {"T-1001", "T-1002"}

    open_high = tool.run(SearchTicketsInput(priority="high", open_only=True))
    assert open_high["count"] == 2  # open + in_progress both unresolved

    resolved = tool.run(SearchTicketsInput(status="resolved"))
    assert resolved["count"] == 1
    assert resolved["tickets"][0]["ticket_code"] == "T-1004"


def test_search_tickets_by_customer_and_category(seeded_db):
    tool = SearchTicketsTool(seeded_db)
    result = tool.run(SearchTicketsInput(customer_code="C-001", category="billing"))
    assert result["count"] == 2
    by_name = tool.run(SearchTicketsInput(customer_name="Ben"))
    assert by_name["count"] == 2


def test_search_tickets_input_validation():
    with pytest.raises(Exception):
        SearchTicketsInput(priority="critical")
    with pytest.raises(Exception):
        SearchTicketsInput(status="deleted")
    with pytest.raises(Exception):
        SearchTicketsInput(limit=0)


def test_get_ticket_details(seeded_db):
    tool = GetTicketDetailsTool(seeded_db)
    from app.tools.ticket_tools import GetTicketDetailsInput

    detail = tool.run(GetTicketDetailsInput(ticket_code="T-1001"))
    assert detail["ticket_code"] == "T-1001"
    assert detail["customer"]["customer_code"] == "C-001"
    with pytest.raises(NotFoundError):
        tool.run(GetTicketDetailsInput(ticket_code="T-9999"))
    with pytest.raises(ToolExecutionError):
        tool.run(GetTicketDetailsInput())


def test_get_customer(seeded_db):
    tool = GetCustomerTool(seeded_db)
    from app.tools.customer_tools import GetCustomerInput

    customer = tool.run(GetCustomerInput(customer_code="C-001"))
    assert customer["name"] == "Alice Brooks"
    via_ticket = tool.run(GetCustomerInput(ticket_code="T-1003"))
    assert via_ticket["customer_code"] == "C-003"
    with pytest.raises(ToolExecutionError):
        tool.run(GetCustomerInput(customer_code="C-999"))
    with pytest.raises(ValueError):
        GetCustomerInput()


def test_analyze_ticket_trends(seeded_db):
    tool = AnalyzeTicketTrendsTool(seeded_db)
    from app.tools.analytics_tools import AnalyzeTrendsInput

    result = tool.run(AnalyzeTrendsInput())
    assert result["total_tickets"] == 5
    assert result["by_status"]["open"] == 2
    assert result["by_priority"]["high"] == 2
    assert result["by_category"]["billing"] == 3
    categories = [r["category"] for r in result["recurring_issues"]]
    assert "billing" in categories
    billing = next(r for r in result["recurring_issues"] if r["category"] == "billing")
    assert billing["ticket_count"] == 3


def test_analyze_ticket_trends_open_only(seeded_db):
    tool = AnalyzeTicketTrendsTool(seeded_db)
    from app.tools.analytics_tools import AnalyzeTrendsInput

    result = tool.run(AnalyzeTrendsInput(open_only=True, priority="high"))
    assert result["total_tickets"] == 2


def test_generate_report_markdown_and_csv(seeded_db):
    tool = GenerateReportTool(seeded_db)
    from app.tools.report_tools import GenerateReportInput

    md = tool.run(GenerateReportInput(format="markdown"))
    assert md["format"] == "markdown"
    assert md["ticket_count"] == 5
    assert "OpsPilot AI Management Report" in md["content"]
    assert "Recommendations" in md["content"]
    assert md["summary"]["high_priority_open"] == 3

    csv_report = tool.run(GenerateReportInput(format="csv", open_only=True))
    assert csv_report["format"] == "csv"
    assert csv_report["ticket_count"] == 4
    assert "ticket_code,customer_code,subject" in csv_report["content"]
    assert "T-1004" not in csv_report["content"]


def test_draft_email_uses_verified_data(seeded_db):
    tool = DraftEmailTool(seeded_db)
    from app.tools.email_tools import DraftEmailInput

    draft = tool.run(DraftEmailInput(ticket_code="T-1001"))
    assert draft["status"] == "draft"
    assert draft["to"] == "alice@example.com"
    assert draft["customer_code"] == "C-001"
    assert "T-1001" in draft["subject"]
    assert "Alice Brooks" in draft["body"]

    with pytest.raises(ToolExecutionError):
        tool.run(DraftEmailInput(ticket_code="T-1001", customer_code="C-002"))
    with pytest.raises(NotFoundError):
        tool.run(DraftEmailInput(ticket_code="T-9999"))


def test_tool_registry_rejects_unknown_tool(seeded_db):
    registry = ToolRegistry(seeded_db)
    assert set(registry.names()) == {
        "search_tickets",
        "get_ticket_details",
        "get_customer",
        "analyze_ticket_trends",
        "draft_email",
        "generate_report",
    }
    with pytest.raises(Exception):
        registry.execute("run_sql", {"query": "DROP TABLE tickets"})
    with pytest.raises(ToolExecutionError):
        registry.execute("search_tickets", {"priority": "invalid"})
