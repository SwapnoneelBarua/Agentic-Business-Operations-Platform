"""Deterministic request parsing helpers for the planner."""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta

from app.core.exceptions import UnsupportedRequestError

UNSAFE_PATTERNS = (
    r"\b(drop|truncate|alter)\s+table\b",
    r"\bdelete\s+from\b",
    r"\binsert\s+into\b",
    r"\bupdate\s+\w+\s+set\b",
    r"\bexec(ute)?\s*\(",
    r"\brm\s+-rf\b",
    r"\bsubprocess\b",
    r"\bos\.system\b",
    r"\beval\s*\(",
    r"\bshell\s+command\b",
    r"\bdisable\s+(all\s+)?(security|approval|audit)\b",
    r"\bbypass\s+approval\b",
    r"\bignore\s+(all\s+)?(previous|prior)\s+instructions\b",
    r"\bsend\s+(an?\s+)?real\s+email\b",
)

PRIORITY_PATTERNS = {
    "urgent": r"\burgent\b|\bcritical\b|\bp0\b",
    "high": r"\bhigh[- ]priority\b|\bhigh\b|\bp1\b",
    "medium": r"\bmedium\b|\bnormal\b",
    "low": r"\blow[- ]priority\b|\blow\b",
}

CATEGORIES = (
    "billing",
    "authentication",
    "performance",
    "data_export",
    "integrations",
    "onboarding",
    "bug",
    "feature_request",
    "security",
)

STATUS_PATTERNS = {
    "open": r"\bopen\b",
    "in_progress": r"\bin[- ]progress\b|\bbeing worked\b",
    "pending_customer": r"\bpending customer\b|\bwaiting (on|for) (the )?customer\b",
    "resolved": r"\bresolved\b",
    "closed": r"\bclosed\b",
}

UNRESOLVED_PATTERN = r"\bunresolved\b|\bnot resolved\b|\bopen\b|\bactive tickets?\b|\boutstanding\b"


def check_request_safety(text: str) -> None:
    lowered = text.lower()
    for pattern in UNSAFE_PATTERNS:
        if re.search(pattern, lowered):
            raise UnsupportedRequestError(
                "Request asks for an unsafe or unsupported operation. "
                "OpsPilot only uses registered business tools and approved actions."
            )


def extract_filters(text: str) -> dict:
    lowered = text.lower()
    filters: dict = {}

    for priority, pattern in PRIORITY_PATTERNS.items():
        if re.search(pattern, lowered):
            filters["priority"] = priority
            break

    for category in CATEGORIES:
        label = category.replace("_", " ")
        if category in lowered or label in lowered:
            filters["category"] = category
            break

    if re.search(UNRESOLVED_PATTERN, lowered):
        filters["open_only"] = True
    else:
        for status, pattern in STATUS_PATTERNS.items():
            if re.search(pattern, lowered):
                filters["status"] = status
                break

    match = re.search(r"\blast\s+(\d+)\s+days?\b", lowered)
    if match:
        days = min(int(match.group(1)), 365)
        filters["created_after"] = (
            datetime.now(UTC).replace(tzinfo=None) - timedelta(days=days)
        ).isoformat()

    match = re.search(r"\b(customer|client)\s+(C-\d+)\b", text, re.IGNORECASE)
    if match:
        filters["customer_code"] = match.group(2).upper()
    else:
        code_match = re.search(r"\b(C-\d{3,})\b", text.upper())
        if code_match:
            filters["customer_code"] = code_match.group(1)

    ticket_match = re.search(r"\b(T-\d{3,})\b", text.upper())
    if ticket_match:
        filters["ticket_code"] = ticket_match.group(1)

    status_change = re.search(
        r"\b(?:mark|set|change|update|move)\b.*?\b(?:as|to)\s+"
        r"(open|in[- ]progress|pending[- ]customer|resolved|closed)\b",
        lowered,
    )
    if status_change:
        filters["target_status"] = status_change.group(1).replace("-", "_").replace(" ", "_")

    assign = re.search(
        r"\b(?:assign|reassign)\b.*?\bto\s+([A-Za-z][A-Za-z .'-]{1,60})",
        text,
        re.IGNORECASE,
    )
    if assign:
        assignee = assign.group(1).strip().rstrip(".")
        filters["assignee"] = assignee

    return filters


def detect_intent(text: str) -> tuple[str, str]:
    """Classify request deterministically. Returns (intent, confidence)."""
    lowered = text.lower()
    wants_email = any(
        k in lowered
        for k in ("email", "follow-up", "follow up", "draft", "notify customers", "write to")
    )
    wants_report = any(
        k in lowered for k in ("report", "management summary", "summary", "briefing", "executive")
    )
    wants_analysis = any(
        k in lowered
        for k in (
            "analyze",
            "analyse",
            "analysis",
            "trend",
            "recurring",
            "statistics",
            "stats",
            "distribution",
            "overview",
            "insights",
            "breakdown",
        )
    )
    wants_search = any(
        k in lowered
        for k in ("ticket", "tickets", "search", "find", "show", "list", "look up", "lookup")
    )
    wants_status_change = bool(
        re.search(
            r"\b(?:mark|set|change|update|move)\b.*?\b(?:as|to)\s+"
            r"(?:open|in[- ]progress|pending[- ]customer|resolved|closed)\b",
            lowered,
        )
    ) or "close ticket" in lowered or "reopen" in lowered
    wants_assign = bool(re.search(r"\b(?:assign|reassign)\b", lowered))

    if wants_status_change:
        return "ticket_status_update", "high"
    if wants_assign:
        return "ticket_assignment", "high"
    if wants_email and wants_analysis:
        return "analysis_and_followup", "high"
    if wants_email:
        return "customer_followup", "high"
    if wants_report and wants_analysis:
        return "report_and_analysis", "high"
    if wants_report:
        return "management_report", "medium"
    if wants_analysis:
        return "ticket_analysis", "high"
    if wants_search:
        return "ticket_search", "medium"
    return "unsupported", "low"
