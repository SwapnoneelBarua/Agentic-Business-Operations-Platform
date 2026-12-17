"""Tests for permission checks and security helpers."""

from app.core.config import Settings
from app.core.security import hash_password, verify_password
from app.integrations.llm.factory import check_llm_status


def test_password_hash_roundtrip():
    hashed = hash_password("secret-pass")
    assert hashed != "secret-pass"
    assert verify_password("secret-pass", hashed)
    assert not verify_password("wrong", hashed)
    assert not verify_password("secret-pass", "malformed")


def test_llm_status_reports_unavailable_provider():
    config = Settings(llm_provider="none")
    status = check_llm_status(config)
    assert status["available"] is False
    assert "disabled" in status["message"].lower()


def test_llm_status_reports_unreachable_ollama():
    config = Settings(
        llm_provider="ollama",
        llm_model="missing-model",
        ollama_base_url="http://127.0.0.1:9",
        llm_timeout_seconds=1.0,
    )
    status = check_llm_status(config)
    assert status["available"] is False
    assert status["model"] == "missing-model"
    assert "cannot reach" in status["message"].lower()
