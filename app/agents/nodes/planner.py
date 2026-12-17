"""Workflow planning node."""

from __future__ import annotations

import json
from pathlib import Path

from app.agents.parsing import check_request_safety, detect_intent, extract_filters
from app.agents.state import AgentState, add_step
from app.core.exceptions import UnsupportedRequestError
from app.core.logging import get_logger, log_event
from app.integrations.llm.providers import LLMClient

logger = get_logger(__name__)
PROMPT_DIR = Path(__file__).resolve().parent.parent / "prompts"

SUPPORTED_INTENTS = {
    "ticket_search",
    "ticket_analysis",
    "management_report",
    "report_and_analysis",
    "customer_followup",
    "analysis_and_followup",
    "ticket_status_update",
    "ticket_assignment",
    "unsupported",
}


def _load_prompt(name: str) -> str:
    path = PROMPT_DIR / name
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _llm_classify_intent(llm: LLMClient, user_request: str) -> str | None:
    prompt = (
        f"Classify this business operations request into one intent from: "
        f"{', '.join(sorted(SUPPORTED_INTENTS))}.\n"
        f"Request: {user_request}\n"
        'Respond with JSON only: {"intent": "<intent>"}'
    )
    try:
        response = llm.complete(_load_prompt("planner.md"), prompt, max_tokens=128)
        data = json.loads(response.content.strip().strip("`").removeprefix("json").strip())
        intent = str(data.get("intent", "")).strip()
        if intent in SUPPORTED_INTENTS:
            return intent
    except Exception as exc:  # noqa: BLE001 - fall back to deterministic classification
        log_event(logger, "llm_intent_failed", error=str(exc))
    return None


def classify_node(state: AgentState, *, llm: LLMClient | None = None) -> AgentState:
    user_request = state["user_request"]
    try:
        check_request_safety(user_request)
    except UnsupportedRequestError as exc:
        return {
            **state,
            "intent": "unsupported",
            "intent_confidence": "high",
            "errors": [*state.get("errors", []), exc.message],
            "steps": add_step(state, "intent_classification", "rejected", exc.message),
        }

    intent, confidence = detect_intent(user_request)
    llm_used = False
    if llm is not None and intent != "unsupported":
        llm_intent = _llm_classify_intent(llm, user_request)
        if llm_intent and llm_intent != "unsupported":
            intent = llm_intent
            confidence = "high"
            llm_used = True

    filters = extract_filters(user_request)
    steps = add_step(
        state,
        "intent_classification",
        "completed",
        f"intent={intent} confidence={confidence} llm_used={llm_used}",
    )
    log_event(logger, "intent_classified", run_id=state.get("run_id", ""), intent=intent)
    return {
        **state,
        "intent": intent,
        "intent_confidence": confidence,
        "llm_used": llm_used,
        "steps": steps,
        # stash filters in analysis temporarily; plan_node converts them to steps
        "analysis": {"_filters": filters},
    }


def build_plan(intent: str, filters: dict, max_email_drafts: int) -> list[dict]:
    search_args: dict = {"limit": 100}
    if filters.get("open_only"):
        search_args["open_only"] = True
    for key in ("status", "priority", "category", "customer_code", "created_after"):
        if filters.get(key):
            search_args[key] = filters[key]

    trend_args = {k: v for k, v in search_args.items() if k != "limit"}
    trend_args.pop("customer_code", None)

    if intent == "ticket_search":
        return [
            {
                "step": "Search matching tickets",
                "tool": "search_tickets",
                "arguments": search_args,
                "description": "Search support tickets with extracted filters.",
            }
        ]
    if intent == "ticket_analysis":
        return [
            {
                "step": "Search matching tickets",
                "tool": "search_tickets",
                "arguments": search_args,
                "description": "Retrieve tickets matching the request filters.",
            },
            {
                "step": "Analyze ticket trends",
                "tool": "analyze_ticket_trends",
                "arguments": trend_args,
                "description": "Calculate distributions and recurring issues.",
            },
        ]
    if intent in ("management_report", "report_and_analysis"):
        return [
            {
                "step": "Analyze ticket trends",
                "tool": "analyze_ticket_trends",
                "arguments": trend_args,
                "description": "Calculate ticket statistics and recurring issues.",
            },
            {
                "step": "Generate management report",
                "tool": "generate_report",
                "arguments": {**trend_args, "format": "markdown"},
                "description": "Produce a Markdown management report.",
            },
        ]
    if intent in ("customer_followup", "analysis_and_followup"):
        steps = [
            {
                "step": "Search matching tickets",
                "tool": "search_tickets",
                "arguments": search_args,
                "description": "Retrieve affected tickets.",
            },
            {
                "step": "Analyze ticket trends",
                "tool": "analyze_ticket_trends",
                "arguments": trend_args,
                "description": "Identify recurring issues for the summary.",
            },
            {
                "step": "Draft customer follow-up emails",
                "tool": "draft_email",
                "arguments": {"_fanout_ticket_codes": True, "tone": "professional"},
                "description": f"Draft follow-up email for up to {max_email_drafts} affected customers.",
            },
        ]
        return steps
    if intent == "ticket_status_update":
        ticket_code = filters.get("ticket_code", "")
        new_status = filters.get("target_status", "resolved")
        return [
            {
                "step": "Verify ticket exists",
                "tool": "get_ticket_details",
                "arguments": {"ticket_code": ticket_code},
                "description": "Verify the ticket exists before proposing a status change.",
            },
            {
                "step": "Propose ticket status update",
                "tool": "propose_ticket_status_update",
                "arguments": {"ticket_code": ticket_code, "status": new_status},
                "description": "Create an approval request for the status update.",
            },
        ]
    if intent == "ticket_assignment":
        ticket_code = filters.get("ticket_code", "")
        return [
            {
                "step": "Verify ticket exists",
                "tool": "get_ticket_details",
                "arguments": {"ticket_code": ticket_code},
                "description": "Verify the ticket exists before proposing an assignment.",
            },
            {
                "step": "Propose ticket assignment",
                "tool": "propose_ticket_assignment",
                "arguments": {
                    "ticket_code": ticket_code,
                    "assignee": filters.get("assignee", "Support Team"),
                },
                "description": "Create an approval request for the assignment.",
            },
        ]
    return []


def plan_node(state: AgentState, *, max_email_drafts: int = 10) -> AgentState:
    intent = state.get("intent", "unsupported")
    filters = (state.get("analysis") or {}).get("_filters", {})
    if intent == "unsupported":
        message = (
            "Request is not supported. OpsPilot can search tickets, analyze trends, "
            "generate reports, draft customer emails, and propose ticket updates."
        )
        return {
            **state,
            "plan": [],
            "errors": [*state.get("errors", []), message],
            "steps": add_step(state, "task_planning", "rejected", message),
        }
    plan = build_plan(intent, filters, max_email_drafts)
    steps = add_step(
        state,
        "task_planning",
        "completed",
        f"{len(plan)} planned steps: " + ", ".join(s["tool"] for s in plan),
    )
    return {**state, "plan": plan, "steps": steps}
