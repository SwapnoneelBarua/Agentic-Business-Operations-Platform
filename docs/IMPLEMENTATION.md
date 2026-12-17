# Implementation Notes

## Tools

| Tool | Input model | Behaviour |
| --- | --- | --- |
| `search_tickets` | `SearchTicketsInput` | Filters by status, priority, category, customer code/name, open-only, date range, limit. |
| `get_ticket_details` | `GetTicketDetailsInput` | Returns ticket plus customer by code or id. |
| `get_customer` | `GetCustomerInput` | Looks up customer by code, id, or ticket code. |
| `analyze_ticket_trends` | `AnalyzeTrendsInput` | Counts, status/priority/category distributions, top customers, monthly trend, recurring issues. |
| `draft_email` | `DraftEmailInput` | Builds a follow-up email draft from verified ticket and customer data; rejects mismatched customer codes. |
| `generate_report` | `GenerateReportInput` | Builds Markdown or CSV report with statistics, findings, recommendations. |

Invalid inputs raise `ToolExecutionError`; unknown tool names raise `ToolNotFoundError`.

## Intents and plans

| Intent | Example | Tools |
| --- | --- | --- |
| `ticket_search` | "Find urgent tickets for C-003" | `search_tickets` |
| `ticket_analysis` | "Analyze ticket trends for billing" | `search_tickets`, `analyze_ticket_trends` |
| `management_report` | "Generate a management report" | `analyze_ticket_trends`, `generate_report` |
| `report_and_analysis` | "Analyze trends and prepare a report" | `analyze_ticket_trends`, `generate_report` |
| `customer_followup` | "Draft follow-up emails for open tickets" | `search_tickets`, `analyze_ticket_trends`, `draft_email` (fan-out) |
| `analysis_and_followup` | Full manager request | `search_tickets`, `analyze_ticket_trends`, `draft_email` (fan-out) |
| `ticket_status_update` | "Mark ticket T-1001 as resolved" | `get_ticket_details`, proposal |
| `ticket_assignment` | "Assign ticket T-1001 to Priya Nair" | `get_ticket_details`, proposal |
| `unsupported` | Unsafe or unrelated request | none |

## Safety controls

- Requests matching SQL, shell, code-execution, approval-bypass, or prompt-injection patterns are
  rejected in `classify` before any LLM call or tool execution.
- The planner can only select tools present in `ToolRegistry`; the LLM cannot add tools.
- Consequential actions require an `ApprovalRequest`; execution is gated on `status == "approved"`.
- Email sending uses `SimulatedEmailProvider`; no network call is made.
- Optional `API_KEY` enforces `X-API-Key` on all business endpoints; `/health` stays public.

## Database seeding

`scripts/seed_database.py` creates 24 synthetic customers and 120 synthetic tickets with realistic
dates, priorities, statuses, categories, assignees, and resolution summaries. It is idempotent
(skips if data exists) and supports `--force` to reseed. All names, emails, and companies are
synthetic (`@example.com`).

## Error handling

- `OpsPilotError` subclasses map to JSON responses `{"error": "<code>", "detail": "<message>"}`.
- Tool failures are recorded in workflow `tool_results` and surfaced by the verification node.
- Unexpected workflow exceptions mark the run `failed` with the error message persisted.
- LLM unavailability falls back to deterministic classification and summaries.

## Tests

- `tests/unit`: tools, services, permissions/LLM status.
- `tests/integration`: API endpoints, full workflow scenarios.
- `tests/security`: approval guards, API key authorization, prompt-injection/unsafe request guards.
- `tests/evaluation`: response grounding and tool selection.
- `evals/run_evaluation.py`: runs the JSONL dataset against the seeded database.
