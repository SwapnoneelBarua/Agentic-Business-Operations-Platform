"""Agent and application tracing helpers."""

from __future__ import annotations

from contextlib import contextmanager
from time import perf_counter

from app.core.logging import get_logger, log_event

logger = get_logger("opspilot.trace")


@contextmanager
def trace_span(name: str, **fields):
    """Log duration and outcome of a named operation."""
    started = perf_counter()
    try:
        yield
    finally:
        log_event(
            logger,
            "trace_span",
            span=name,
            duration_ms=round((perf_counter() - started) * 1000, 2),
            **fields,
        )
