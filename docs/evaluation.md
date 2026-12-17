# Evaluation

`evals/datasets/agent_tasks.jsonl` contains sample business tasks with expected capabilities.
`evals/run_evaluation.py` runs each task through `WorkflowService` against the seeded database and
reports pass/fail using the deterministic checks in `evals/metrics.py`:

- the run must finish as `completed` or `awaiting_approval`;
- summarization tasks must produce non-empty report content.

Run it after seeding:

```powershell
python scripts/seed_database.py
python evals/run_evaluation.py
```

The test suite also includes evaluation-style tests under `tests/evaluation/` for response
grounding and tool selection.
