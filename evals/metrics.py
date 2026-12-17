"""Evaluation metrics for agent runs."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TaskResult:
    task: str
    expected_capabilities: list[str]
    intent: str = ""
    status: str = ""
    tools_called: list[str] = field(default_factory=list)
    report: str = ""
    approval_required: bool = False
    passed: bool = False
    notes: str = ""


def evaluate_result(result: TaskResult) -> bool:
    """Basic deterministic pass check: run completed or paused for approval, and produced output."""
    if result.status not in ("completed", "awaiting_approval"):
        return False
    if result.expected_capabilities and "summarization" in result.expected_capabilities:
        return bool(result.report.strip())
    return True


def summarize(results: list[TaskResult]) -> dict:
    total = len(results)
    passed = sum(1 for r in results if r.passed)
    return {
        "total": total,
        "passed": passed,
        "pass_rate": round(passed / total, 2) if total else 0.0,
    }
