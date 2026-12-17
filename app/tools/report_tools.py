"""Report generation logic and tool."""

from __future__ import annotations

import csv
import io
from collections import Counter
from datetime import UTC, datetime

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.repositories import TicketRepository


def build_report_data(db: Session, *, status=None, priority=None, category=None, open_only=False) -> dict:
    repo = TicketRepository(db)
    tickets = repo.search(
        status=status,
        priority=priority,
        category=category,
        open_only=open_only,
        limit=500,
    )
    status_counts = Counter(t.status for t in tickets)
    priority_counts = Counter(t.priority for t in tickets)
    category_counts = Counter(t.category for t in tickets)
    recurring = repo.recurring_issues(tickets, min_count=2)
    high_open = [t for t in tickets if t.priority in ("high", "urgent") and t.status not in ("resolved", "closed")]
    return {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "filters": {
            "status": status,
            "priority": priority,
            "category": category,
            "open_only": open_only,
        },
        "ticket_count": len(tickets),
        "by_status": dict(status_counts),
        "by_priority": dict(priority_counts),
        "by_category": dict(category_counts),
        "high_priority_open": len(high_open),
        "recurring_issues": recurring,
        "tickets": tickets,
    }


def render_markdown_report(data: dict) -> str:
    lines = [
        "# OpsPilot AI Management Report",
        "",
        f"Generated: {data['generated_at']}",
        f"Total tickets analysed: {data['ticket_count']}",
        f"Unresolved high/urgent tickets: {data['high_priority_open']}",
        "",
        "## Status Distribution",
        "",
    ]
    for key, count in sorted(data["by_status"].items(), key=lambda kv: -kv[1]):
        lines.append(f"- {key}: {count}")
    lines += ["", "## Priority Distribution", ""]
    for key, count in sorted(data["by_priority"].items(), key=lambda kv: -kv[1]):
        lines.append(f"- {key}: {count}")
    lines += ["", "## Issue Categories", ""]
    for key, count in sorted(data["by_category"].items(), key=lambda kv: -kv[1]):
        lines.append(f"- {key}: {count}")

    lines += ["", "## Recurring Issues", ""]
    if data["recurring_issues"]:
        for issue in data["recurring_issues"]:
            keywords = ", ".join(issue["keywords"]) or "n/a"
            lines.append(
                f"- **{issue['category']}**: {issue['ticket_count']} tickets "
                f"(keywords: {keywords})"
            )
    else:
        lines.append("- No recurring issues detected in the selected data.")

    lines += ["", "## Key Findings", ""]
    if data["ticket_count"]:
        top_category = max(data["by_category"].items(), key=lambda kv: kv[1])
        top_priority = max(data["by_priority"].items(), key=lambda kv: kv[1])
        lines.append(f"- Most frequent category: {top_category[0]} ({top_category[1]} tickets).")
        lines.append(f"- Most frequent priority: {top_priority[0]} ({top_priority[1]} tickets).")
        lines.append(f"- {data['high_priority_open']} high/urgent tickets remain unresolved.")
    else:
        lines.append("- No tickets matched the selected filters.")

    lines += ["", "## Recommendations", ""]
    if data["recurring_issues"]:
        top = data["recurring_issues"][0]
        lines.append(
            f"- Prioritise a root-cause review for '{top['category']}' "
            f"({top['ticket_count']} tickets)."
        )
    if data["high_priority_open"]:
        lines.append("- Assign high/urgent unresolved tickets to senior support staff.")
    lines.append("- Schedule a follow-up review once resolutions are updated.")
    lines.append("")
    return "\n".join(lines)


def render_csv_report(data: dict) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "ticket_code",
            "customer_code",
            "subject",
            "priority",
            "status",
            "category",
            "assignee",
            "created_at",
        ]
    )
    for ticket in data["tickets"]:
        writer.writerow(
            [
                ticket.ticket_code,
                ticket.customer.customer_code if ticket.customer else "",
                ticket.subject,
                ticket.priority,
                ticket.status,
                ticket.category,
                ticket.assignee,
                ticket.created_at.isoformat(),
            ]
        )
    return buffer.getvalue()


class GenerateReportInput(BaseModel):
    status: str | None = None
    priority: str | None = None
    category: str | None = None
    open_only: bool = False
    format: str = "markdown"


class GenerateReportTool:
    name = "generate_report"
    description = "Generate a management report with statistics, findings and recommendations."
    input_model = GenerateReportInput

    def __init__(self, db: Session) -> None:
        self.db = db

    def run(self, params: GenerateReportInput) -> dict:
        data = build_report_data(
            self.db,
            status=params.status,
            priority=params.priority,
            category=params.category,
            open_only=params.open_only,
        )
        fmt = params.format.lower()
        if fmt == "csv":
            content = render_csv_report(data)
            filename = "opspilot_report.csv"
        else:
            content = render_markdown_report(data)
            filename = "opspilot_report.md"
        return {
            "format": fmt,
            "filename": filename,
            "content": content,
            "ticket_count": data["ticket_count"],
            "summary": {
                "by_status": data["by_status"],
                "by_priority": data["by_priority"],
                "by_category": data["by_category"],
                "high_priority_open": data["high_priority_open"],
                "recurring_issues": [
                    {
                        "category": i["category"],
                        "ticket_count": i["ticket_count"],
                        "keywords": i["keywords"],
                    }
                    for i in data["recurring_issues"]
                ],
            },
        }
