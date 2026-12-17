# API

The API is served by FastAPI at `http://127.0.0.1:8000`. Interactive OpenAPI documentation is
available at `/docs`. All business endpoints accept an optional `X-API-Key` header; it is required
when `API_KEY` is set in the environment.

## Health

- `GET /api/v1/health` returns `{"status": "ok"}`.
- `GET /api/v1/health/details` returns database connectivity and LLM status.
- `GET /api/v1/llm/status` returns provider, model, availability, and message.

## Tickets

- `GET /api/v1/tickets` — filter by `status`, `priority`, `category`, `customer_code`,
  `customer_name`, `open_only`, `search`, `created_after`, `created_before`, `limit`, `offset`.
- `GET /api/v1/tickets/stats` — totals, open, high-priority open, resolved, distributions.
- `GET /api/v1/tickets/open` — unresolved tickets.
- `GET /api/v1/tickets/{ticket_id}` — ticket details with customer.
- `PATCH /api/v1/tickets/{ticket_id}` — update status, priority, assignee, resolution summary.

## Customers

- `GET /api/v1/customers` — list/search with `q`.
- `GET /api/v1/customers/{customer_id}` — customer details.
- `GET /api/v1/customers/{customer_id}/tickets` — customer's tickets.

## Workflows

- `POST /api/v1/workflows` with `{"request": "..."}` — run the agent workflow and return the run.
- `GET /api/v1/workflows` — recent workflow summaries.
- `GET /api/v1/workflows/{run_id}` — full run with steps, tool calls, report, drafts.

## Approvals

- `GET /api/v1/approvals` — filter by `status`, `run_id`.
- `GET /api/v1/approvals/{approval_id}` — approval details.
- `POST /api/v1/approvals/{approval_id}/approve` — approve and execute (optional `{"note": "..."}`).
- `POST /api/v1/approvals/{approval_id}/reject` — reject (optional `{"note": "..."}`).

## Reports

- `GET /api/v1/reports/analysis` — ticket counts, distributions, recurring issues.
- `POST /api/v1/reports/generate` — body `{status, priority, category, open_only, format}`.
- `GET /api/v1/reports/generate` — query version with `format=markdown|csv`.
