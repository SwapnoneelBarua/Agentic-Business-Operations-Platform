"""Tests for API authorization."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.session import get_db
from app.main import app


@pytest.fixture
def secured_client(seeded_db):
    original = settings.api_key
    settings.api_key = "test-secret-key"

    def override_get_db():
        yield seeded_db

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    try:
        yield client
    finally:
        app.dependency_overrides.clear()
        settings.api_key = original


def test_api_key_required_when_configured(secured_client):
    response = secured_client.get("/api/v1/tickets")
    assert response.status_code == 401

    wrong = secured_client.get("/api/v1/tickets", headers={"X-API-Key": "wrong"})
    assert wrong.status_code == 401

    ok = secured_client.get("/api/v1/tickets", headers={"X-API-Key": "test-secret-key"})
    assert ok.status_code == 200


def test_health_is_public_even_with_api_key(secured_client):
    assert secured_client.get("/api/v1/health").status_code == 200


def test_approval_endpoints_require_api_key(secured_client):
    assert secured_client.get("/api/v1/approvals").status_code == 401
    assert secured_client.post("/api/v1/approvals/1/approve", json={}).status_code == 401
