"""Language model provider configuration and clients."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.config import settings
from app.core.exceptions import LLMUnavailableError


@dataclass
class LLMResponse:
    content: str
    provider: str
    model: str


class LLMClient(Protocol):
    provider: str
    model: str

    def complete(self, system: str, prompt: str, *, max_tokens: int | None = None) -> LLMResponse:
        ...

    def check_connectivity(self) -> tuple[bool, str]:
        ...


class OllamaClient:
    provider = "ollama"

    def __init__(self, model: str, base_url: str, timeout: float = 30.0) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def complete(self, system: str, prompt: str, *, max_tokens: int | None = None) -> LLMResponse:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "options": {"num_predict": max_tokens or settings.llm_max_tokens},
        }
        try:
            response = httpx.post(
                f"{self.base_url}/api/chat", json=payload, timeout=self.timeout
            )
        except httpx.HTTPError as exc:
            raise LLMUnavailableError(
                f"Cannot reach Ollama at {self.base_url}: {exc}"
            ) from exc
        if response.status_code == 404:
            raise LLMUnavailableError(
                f"Ollama model '{self.model}' is not available. Run: ollama pull {self.model}"
            )
        if response.status_code >= 400:
            raise LLMUnavailableError(
                f"Ollama returned HTTP {response.status_code}: {response.text[:200]}"
            )
        data = response.json()
        return LLMResponse(
            content=data.get("message", {}).get("content", ""),
            provider=self.provider,
            model=self.model,
        )

    def check_connectivity(self) -> tuple[bool, str]:
        try:
            response = httpx.get(f"{self.base_url}/api/tags", timeout=min(self.timeout, 5.0))
        except httpx.HTTPError as exc:
            return False, f"Cannot reach Ollama at {self.base_url}: {exc}"
        if response.status_code >= 400:
            return False, f"Ollama returned HTTP {response.status_code}"
        names = [m.get("name", "") for m in response.json().get("models", [])]
        if self.model not in names and f"{self.model}:latest" not in names:
            return False, (
                f"Model '{self.model}' not found in Ollama. Available: {', '.join(names) or 'none'}. "
                f"Run: ollama pull {self.model}"
            )
        return True, f"Ollama ready with model '{self.model}'."


class OpenAICompatibleClient:
    provider = "openai"

    def __init__(
        self,
        model: str,
        base_url: str,
        api_key: str = "",
        timeout: float = 30.0,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def complete(self, system: str, prompt: str, *, max_tokens: int | None = None) -> LLMResponse:
        if not self.base_url:
            raise LLMUnavailableError("LLM_BASE_URL is not configured for the OpenAI provider.")
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": max_tokens or settings.llm_max_tokens,
            "temperature": 0.2,
        }
        try:
            response = httpx.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers=self._headers(),
                timeout=self.timeout,
            )
        except httpx.HTTPError as exc:
            raise LLMUnavailableError(
                f"Cannot reach OpenAI-compatible API at {self.base_url}: {exc}"
            ) from exc
        if response.status_code >= 400:
            raise LLMUnavailableError(
                f"LLM API returned HTTP {response.status_code}: {response.text[:200]}"
            )
        data = response.json()
        choices = data.get("choices") or []
        content = choices[0].get("message", {}).get("content", "") if choices else ""
        return LLMResponse(content=content, provider=self.provider, model=self.model)

    def check_connectivity(self) -> tuple[bool, str]:
        if not self.base_url:
            return False, "LLM_BASE_URL is not configured for the OpenAI provider."
        try:
            response = httpx.get(
                f"{self.base_url}/models", headers=self._headers(), timeout=min(self.timeout, 5.0)
            )
        except httpx.HTTPError as exc:
            return False, f"Cannot reach LLM API at {self.base_url}: {exc}"
        if response.status_code >= 400:
            return False, f"LLM API returned HTTP {response.status_code}: {response.text[:200]}"
        try:
            models = [m.get("id", "") for m in response.json().get("data", [])]
        except (ValueError, AttributeError):
            models = []
        if models and self.model not in models:
            return False, (
                f"Model '{self.model}' not listed by provider. Available: {', '.join(models[:10])}"
            )
        return True, f"OpenAI-compatible provider ready with model '{self.model}'."


def parse_json_response(content: str) -> dict:
    """Extract a JSON object from an LLM response, tolerating code fences."""
    text = content.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except json.JSONDecodeError:
                pass
    raise ValueError(f"LLM response was not valid JSON: {content[:200]}")
