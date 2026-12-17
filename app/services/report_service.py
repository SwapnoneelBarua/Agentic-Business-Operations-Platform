"""Report business operations."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.tools.report_tools import (
    build_report_data,
    render_csv_report,
    render_markdown_report,
)


class ReportService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def generate(
        self,
        *,
        status: str | None = None,
        priority: str | None = None,
        category: str | None = None,
        open_only: bool = False,
        fmt: str = "markdown",
    ) -> dict:
        data = build_report_data(
            self.db,
            status=status,
            priority=priority,
            category=category,
            open_only=open_only,
        )
        if fmt.lower() == "csv":
            return {
                "format": "csv",
                "content": render_csv_report(data),
                "filename": "opspilot_report.csv",
                "ticket_count": data["ticket_count"],
            }
        return {
            "format": "markdown",
            "content": render_markdown_report(data),
            "filename": "opspilot_report.md",
            "ticket_count": data["ticket_count"],
        }

    def analysis(self) -> dict:
        data = build_report_data(self.db)
        return {
            "ticket_count": data["ticket_count"],
            "by_status": data["by_status"],
            "by_priority": data["by_priority"],
            "by_category": data["by_category"],
            "high_priority_open": data["high_priority_open"],
            "recurring_issues": [
                {
                    "category": i["category"],
                    "ticket_count": i["ticket_count"],
                    "keywords": i["keywords"],
                    "sample_subjects": i["sample_subjects"],
                }
                for i in data["recurring_issues"]
            ],
        }
