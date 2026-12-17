"""Registration point for approved agent tools."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.exceptions import ToolExecutionError, ToolNotFoundError
from app.tools.analytics_tools import AnalyzeTicketTrendsTool
from app.tools.customer_tools import GetCustomerTool
from app.tools.email_tools import DraftEmailTool
from app.tools.report_tools import GenerateReportTool
from app.tools.ticket_tools import GetTicketDetailsTool, SearchTicketsTool


class RegisteredTool:
    def __init__(self, name: str, description: str, input_model: type[BaseModel], runner: Any) -> None:
        self.name = name
        self.description = description
        self.input_model = input_model
        self.runner = runner

    def execute(self, arguments: dict) -> dict:
        try:
            params = self.input_model.model_validate(arguments or {})
        except Exception as exc:
            raise ToolExecutionError(f"Invalid input for tool '{self.name}': {exc}") from exc
        return self.runner.run(params)


class ToolRegistry:
    """Allowlist of business tools the agent may call. No arbitrary code execution."""

    def __init__(self, db: Session) -> None:
        self._tools: dict[str, RegisteredTool] = {}
        for tool in (
            SearchTicketsTool(db),
            GetTicketDetailsTool(db),
            GetCustomerTool(db),
            AnalyzeTicketTrendsTool(db),
            DraftEmailTool(db),
            GenerateReportTool(db),
        ):
            self._tools[tool.name] = RegisteredTool(
                tool.name, tool.description, tool.input_model, tool
            )

    def names(self) -> list[str]:
        return list(self._tools)

    def describe(self) -> list[dict]:
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.input_model.model_json_schema(),
            }
            for tool in self._tools.values()
        ]

    def get(self, name: str) -> RegisteredTool:
        if name not in self._tools:
            raise ToolNotFoundError(f"Tool '{name}' is not registered.")
        return self._tools[name]

    def execute(self, name: str, arguments: dict) -> dict:
        return self.get(name).execute(arguments)
