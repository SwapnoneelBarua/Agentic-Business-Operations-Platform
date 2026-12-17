"""Language model provider factory."""

from __future__ import annotations

from app.core.config import Settings, settings
from app.integrations.llm.providers import (
    LLMClient,
    OllamaClient,
    OpenAICompatibleClient,
)


def create_llm_client(config: Settings | None = None) -> LLMClient | None:
    """Build the configured LLM client, or return None when disabled."""
    cfg = config or settings
    provider = cfg.llm_provider.strip().lower()
    if provider in ("", "none", "disabled"):
        return None
    if provider == "ollama":
        return OllamaClient(
            model=cfg.llm_model,
            base_url=cfg.ollama_base_url,
            timeout=cfg.llm_timeout_seconds,
        )
    if provider in ("openai", "openai_compatible", "openai-compatible"):
        return OpenAICompatibleClient(
            model=cfg.llm_model,
            base_url=cfg.llm_base_url,
            api_key=cfg.llm_api_key,
            timeout=cfg.llm_timeout_seconds,
        )
    raise ValueError(f"Unsupported LLM_PROVIDER: {cfg.llm_provider}")


def check_llm_status(config: Settings | None = None) -> dict:
    """Return provider, model, availability and a human-readable message."""
    cfg = config or settings
    try:
        client = create_llm_client(cfg)
    except ValueError as exc:
        return {"provider": cfg.llm_provider, "model": cfg.llm_model, "available": False, "message": str(exc)}
    if client is None:
        return {
            "provider": cfg.llm_provider,
            "model": cfg.llm_model,
            "available": False,
            "message": "LLM provider disabled. Deterministic tools still work.",
        }
    ok, message = client.check_connectivity()
    return {
        "provider": client.provider,
        "model": client.model,
        "available": ok,
        "message": message,
    }
