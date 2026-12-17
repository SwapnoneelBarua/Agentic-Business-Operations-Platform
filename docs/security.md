# Security

## Implemented controls

- **Optional API key**: set `API_KEY` in the environment. Business endpoints require
  `X-API-Key`; `/api/v1/health` remains public. Comparison uses `hmac.compare_digest`.
- **Human approval gate**: consequential actions (send emails, update ticket status, assign
  tickets) are stored as `pending` approval requests. Only `approved` actions execute; `rejected`
  and `pending` actions are refused by `ApprovalService.execute()`.
- **Simulated email**: `SimulatedEmailProvider` records a simulated delivery and never sends
  real mail.
- **No arbitrary execution**: the agent can only call allowlisted tools with Pydantic-validated
  inputs. It cannot run SQL, shell commands, or arbitrary Python.
- **Request safety checks**: unsafe patterns (SQL mutation, shell, `eval`, prompt injection,
  approval bypass) are rejected before any LLM call.
- **Audit trail**: workflow and approval events are written to `audit_records`.
- **Password hashing**: PBKDF2-HMAC-SHA256 helper for the user model and admin script.

## Not implemented

- User login sessions, roles, and per-tenant isolation.
- Production secrets management; use environment variables or a secret store outside local dev.
- TLS termination and rate limiting.

Do not expose this MVP to untrusted networks or use it with real customer data without adding
those controls.
