"""Tests for agent response quality."""

from app.services.workflow_service import WorkflowService
from tests.conftest import FakeLLM


def test_analysis_response_is_grounded_in_tool_results(seeded_db):
    run = WorkflowService(seeded_db, llm=None).start("Analyze ticket trends")
    assert "Tickets analysed: 5" in run.report
    assert "billing" in run.report
    assert run.status == "completed"


def test_followup_report_mentions_real_draft_recipients(seeded_db):
    run = WorkflowService(seeded_db, llm=None).start(
        "Analyze unresolved high-priority tickets and draft follow-up emails"
    )
    for draft in run.email_drafts:
        assert draft["to"].endswith("@example.com")
        assert draft["ticket_code"].startswith("T-")
        assert draft["ticket_code"] in run.report


def test_verification_passes_for_valid_runs(seeded_db):
    run = WorkflowService(seeded_db, llm=None).start("Generate a management report")
    verify_steps = [s for s in run.steps if s["step"] == "result_verification"]
    assert verify_steps and verify_steps[0]["status"] == "completed"


def test_mocked_llm_summary_used_for_verified_data(seeded_db):
    llm = FakeLLM("Management summary: billing issues dominate.")
    run = WorkflowService(seeded_db, llm=llm).start("Analyze ticket trends")
    assert "Management summary: billing issues dominate." in run.report
    assert "Verified data" in llm.calls[-1]
