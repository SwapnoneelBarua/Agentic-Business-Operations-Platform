"""Shared pytest fixtures."""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.models import Customer, Ticket
from app.db.session import get_db
from app.integrations.llm.providers import LLMResponse


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    session = TestSession()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def seeded_db(db):
    from datetime import datetime

    customers = [
        Customer(
            customer_code="C-001",
            name="Alice Brooks",
            email="alice@example.com",
            company="Northwind Logistics",
            plan="enterprise",
            status="active",
            country="United States",
        ),
        Customer(
            customer_code="C-002",
            name="Ben Foster",
            email="ben@example.com",
            company="Bluepeak Retail",
            plan="standard",
            status="active",
            country="Canada",
        ),
        Customer(
            customer_code="C-003",
            name="Cara Lopez",
            email="cara@example.com",
            company="Helix Manufacturing",
            plan="business",
            status="active",
            country="Germany",
        ),
    ]
    db.add_all(customers)
    db.flush()

    tickets = [
        Ticket(
            ticket_code="T-1001",
            customer_id=customers[0].id,
            subject="Invoice shows duplicate charge",
            description="Duplicate charge on invoice.",
            priority="high",
            status="open",
            category="billing",
            assignee="",
            created_at=datetime(2026, 11, 20, 10, 0),
            updated_at=datetime(2026, 11, 20, 10, 0),
        ),
        Ticket(
            ticket_code="T-1002",
            customer_id=customers[1].id,
            subject="Unexpected charge after plan change",
            description="Wrong prorated amount.",
            priority="high",
            status="in_progress",
            category="billing",
            assignee="Alex Morgan",
            created_at=datetime(2026, 11, 25, 10, 0),
            updated_at=datetime(2026, 11, 26, 10, 0),
        ),
        Ticket(
            ticket_code="T-1003",
            customer_id=customers[2].id,
            subject="Login fails with SSO redirect loop",
            description="Redirect loop on SSO.",
            priority="urgent",
            status="open",
            category="authentication",
            assignee="",
            created_at=datetime(2026, 12, 1, 10, 0),
            updated_at=datetime(2026, 12, 1, 10, 0),
        ),
        Ticket(
            ticket_code="T-1004",
            customer_id=customers[0].id,
            subject="Receipt not received for last payment",
            description="No receipt email.",
            priority="low",
            status="resolved",
            category="billing",
            assignee="Priya Nair",
            created_at=datetime(2026, 10, 10, 10, 0),
            updated_at=datetime(2026, 10, 11, 10, 0),
            resolved_at=datetime(2026, 10, 11, 10, 0),
            resolution_summary="Receipt resent.",
        ),
        Ticket(
            ticket_code="T-1005",
            customer_id=customers[1].id,
            subject="Slack integration stops posting updates",
            description="No Slack notifications.",
            priority="medium",
            status="pending_customer",
            category="integrations",
            assignee="Sam Patel",
            created_at=datetime(2026, 11, 15, 10, 0),
            updated_at=datetime(2026, 11, 16, 10, 0),
        ),
    ]
    db.add_all(tickets)
    db.commit()
    return db


class FakeLLM:
    """Deterministic LLM stub for tests."""

    provider = "fake"
    model = "fake-model"

    def __init__(self, response: str = "Grounded summary from fake LLM.") -> None:
        self.response = response
        self.calls: list[str] = []

    def complete(self, system: str, prompt: str, *, max_tokens: int | None = None) -> LLMResponse:
        self.calls.append(prompt)
        return LLMResponse(content=self.response, provider=self.provider, model=self.model)

    def check_connectivity(self) -> tuple[bool, str]:
        return True, "fake ready"


class UnavailableLLM:
    provider = "unavailable"
    model = "missing-model"

    def complete(self, system: str, prompt: str, *, max_tokens: int | None = None) -> LLMResponse:
        from app.core.exceptions import LLMUnavailableError

        raise LLMUnavailableError("Model unavailable")

    def check_connectivity(self) -> tuple[bool, str]:
        return False, "Model unavailable"


@pytest.fixture
def fake_llm():
    return FakeLLM()


@pytest.fixture
def api_client(seeded_db):
    from fastapi.testclient import TestClient

    from app.main import app

    def override_get_db():
        yield seeded_db

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    try:
        yield client
    finally:
        app.dependency_overrides.clear()
