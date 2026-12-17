"""Application exception types and handlers."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class OpsPilotError(Exception):
    """Base application error."""

    status_code = 400
    error_code = "opspilot_error"

    def __init__(self, message: str, *, error_code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        if error_code:
            self.error_code = error_code


class NotFoundError(OpsPilotError):
    status_code = 404
    error_code = "not_found"


class ValidationError(OpsPilotError):
    status_code = 422
    error_code = "validation_error"


class ToolExecutionError(OpsPilotError):
    status_code = 400
    error_code = "tool_execution_error"


class ToolNotFoundError(ToolExecutionError):
    status_code = 404
    error_code = "tool_not_found"


class ApprovalError(OpsPilotError):
    status_code = 409
    error_code = "approval_error"


class UnsupportedRequestError(OpsPilotError):
    status_code = 400
    error_code = "unsupported_request"


class LLMUnavailableError(OpsPilotError):
    status_code = 503
    error_code = "llm_unavailable"


def register_exception_handlers(app: FastAPI) -> None:
    """Register JSON exception handlers for application errors."""

    @app.exception_handler(OpsPilotError)
    async def handle_ops_pilot_error(_: Request, exc: OpsPilotError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.error_code, "detail": exc.message},
        )
