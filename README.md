# OpsPilot AI — Agentic Business Operations Platform

OpsPilot AI is an AI-powered business operations assistant. A manager gives a natural-language
instruction, and OpsPilot classifies the intent, plans the work, calls registered business tools,
verifies the results, generates a summary or report, and requests human approval before any
consequential action.

## Business problem

Operations managers spend significant time manually triaging support tickets, spotting recurring
issues, writing management summaries, and drafting customer follow-ups. OpsPilot automates the
read-and-analyse part end to end and keeps a human in the loop for anything that changes state or
contacts a customer.

## Features

- **Natural-language agent workflow** built with LangGraph: intent classification, planning, tool
  selection, tool execution, result verification, response generation, approval proposal.
- **Six validated business tools** (Pydantic inputs): `search_tickets`, `get_ticket_details`,
  `get_customer`, `analyze_ticket_trends`, `draft_email`, `generate_report`.
- **Human-in-the-loop approval** for sending customer emails, updating ticket status, and
  assigning tickets. Rejected actions cannot execute. Every decision is audited.
- **Simulated email sender** — drafts are saved and approval runs a simulated delivery; no real
  email is sent.
- **SQLite development fallback and PostgreSQL support** via `DATABASE_URL`.
- **Seed script** with 24 synthetic customers and 120 synthetic tickets across 9 categories.
- **LLM provider abstraction** for Ollama and OpenAI-compatible APIs, configurable via env vars.
  Deterministic tools and workflows still work when the LLM is unavailable.
- **FastAPI REST API** for tickets, customers, workflows, approvals, reports and health.
- **Streamlit dashboard**: Dashboard, AI Workspace, Ticket Explorer, Approval Center, Reports,
  Settings.
- **Safety guards**: unsafe requests (SQL, shell, prompt injection, approval bypass) are rejected
  before any LLM call; the LLM cannot invoke arbitrary SQL, shell, or Python.
- **Structured JSON logging**, audit records, and 64 automated tests.

## Architecture

```text
Streamlit UI  ──HTTP──▶  FastAPI (/api/v1)
                              │
                              ▼
                    WorkflowService (LangGraph)
   classify ─▶ plan ─▶ select_tools ─▶ execute_tools ─▶ propose_approval
                                             │                 │
                                             ▼                 ▼
                                          verify ─────────▶ respond
                                             │
                              ToolRegistry (allowlisted tools)
                                             │
                              Services / Repositories
                                             │
                          SQLAlchemy models (SQLite / PostgreSQL)
                                             │
                              ApprovalService ─▶ SimulatedEmailProvider
```

See `docs/ARCHITECTURE.md` for details.

## Technology stack

- Python 3.11+
- LangGraph, LangChain Core
- FastAPI, Pydantic v2, pydantic-settings
- SQLAlchemy 2, Alembic
- PostgreSQL (optional) / SQLite (default)
- Streamlit
- httpx, pytest, ruff
- Docker Compose (optional development database)

## Setup on Windows 11 + VS Code

1. Create and activate a virtual environment (PowerShell):

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -e ".[dev]"
   ```

2. Copy `.env.example` to `.env` and adjust values as needed (see below).

3. Initialise the database and load sample data:

   ```powershell
   python scripts/seed_database.py
   ```

   The default `DATABASE_URL` is `sqlite:///./data/opspilot.db`. To reseed from scratch use
   `python scripts/seed_database.py --force`.

   For PostgreSQL, start it with `docker compose up -d db`, set
   `DATABASE_URL=postgresql+psycopg://opspilot:opspilot@localhost:5432/opspilot` in `.env`, and
   run the seed script again.

4. Start the API:

   ```powershell
   uvicorn app.main:app --reload
   ```

   Open `http://127.0.0.1:8000/docs`. Health check: `GET /api/v1/health`.

5. In a second terminal, start the Streamlit dashboard:

   ```powershell
   streamlit run frontend/app.py
   ```

## Environment configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./data/opspilot.db` | SQLAlchemy database URL |
| `API_KEY` | empty | Optional `X-API-Key` gate on business endpoints |
| `LLM_PROVIDER` | `ollama` | `ollama`, `openai`, or `none` |
| `LLM_MODEL` | `llama3.1` | Model name for the selected provider |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `LLM_BASE_URL` | empty | OpenAI-compatible base URL (e.g. `https://api.openai.com/v1`) |
| `LLM_API_KEY` | empty | API key for the OpenAI-compatible provider |
| `LLM_TIMEOUT_SECONDS` | `30` | Request timeout |
| `LLM_MAX_TOKENS` | `1024` | Response token cap |
| `MAX_EMAIL_DRAFTS` | `10` | Max customer emails drafted per workflow |

Example Ollama configuration:

```dotenv
LLM_PROVIDER=ollama
LLM_MODEL=llama3.1
OLLAMA_BASE_URL=http://localhost:11434
```

Example hosted OpenAI-compatible configuration:

```dotenv
LLM_PROVIDER=openai
LLM_MODEL=gpt-4o-mini
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=your-key-here
```

If the selected model or provider is unavailable, `GET /api/v1/llm/status` and the Settings page
report a clear error. Workflows fall back to deterministic classification and summaries.

## Running tests

```powershell
pytest
ruff check .
```

The test suite uses an in-memory SQLite database and a mocked LLM. It covers tools, services,
workflow routing, LLM-unavailable fallbacks, approval/rejection, rejection execution guards,
prompt-injection guards, and the API.

## Example prompts

- "Analyze all unresolved high-priority support tickets, identify recurring issues, prepare a
  management summary and draft follow-up emails for affected customers."
- "Analyze ticket trends for billing issues."
- "Generate a management report for open tickets."
- "Find urgent tickets for customer C-003."
- "Mark ticket T-1001 as resolved."
- "Assign ticket T-1001 to Priya Nair."

## Demonstration walkthrough

1. Run the seed script, API and Streamlit dashboard.
2. Open **Dashboard** and confirm ticket metrics and charts.
3. Open **AI Workspace**, run the first example prompt.
4. Review agent steps, tools called, summary, and email drafts.
5. Open **Approval Center**, preview the proposed action, then approve or reject.
6. Approve: the simulated send is recorded and the approval becomes `executed`.
   Reject: the approval becomes `rejected` and cannot execute.
7. Open **Ticket Explorer** to search/filter tickets and inspect customer details.
8. Open **Reports** to view issue trends and download Markdown or CSV.

## Known limitations

- Email sending is simulated only; no SMTP or provider integration is configured.
- Authentication is a single optional API key; no user login, roles, or multi-tenancy.
- The LangGraph workflow is synchronous; long LLM calls block the request.
- LLM-assisted intent classification and summaries depend on the model's output quality; the
  deterministic planner and tool results remain the source of truth.
- Recurring issue detection uses category grouping and subject keyword frequency.
- No background job queue or scheduled workflows.

## Project layout

- `app/` — API, agent, tools, services, repositories, models, integrations, observability
- `frontend/` — Streamlit dashboard and pages
- `scripts/` — database seeding and user creation
- `tests/` — unit, integration, security, evaluation tests
- `evals/` — evaluation dataset and runner
- `docs/` — architecture, implementation, status, API, security, evaluation notes
- `migrations/` — Alembic environment
