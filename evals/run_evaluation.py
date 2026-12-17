"""Entry point for running agent evaluations against the seeded database."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evals.metrics import TaskResult, evaluate_result, summarize

DATASET = Path(__file__).resolve().parent / "datasets" / "agent_tasks.jsonl"


def load_tasks() -> list[dict]:
    if not DATASET.exists():
        return []
    return [json.loads(line) for line in DATASET.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    from app.db.session import SessionLocal, init_db
    from app.services.workflow_service import WorkflowService

    init_db()
    tasks = load_tasks()
    results: list[TaskResult] = []
    with SessionLocal() as db:
        service = WorkflowService(db, llm=None)
        for task in tasks:
            run = service.start(task["task"])
            result = TaskResult(
                task=task["task"],
                expected_capabilities=task.get("expected_capabilities", []),
                intent=run.intent,
                status=run.status,
                tools_called=[c["tool"] for c in run.tool_calls],
                report=run.report,
                approval_required=run.approval_id is not None,
            )
            result.passed = evaluate_result(result)
            results.append(result)
    for r in results:
        print(f"[{'PASS' if r.passed else 'FAIL'}] {r.task} -> {r.intent}/{r.status}")
    print(summarize(results))


if __name__ == "__main__":
    main()
