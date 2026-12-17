"""Small API client for the Streamlit frontend."""

from __future__ import annotations

import os

import httpx

API_BASE_URL = os.getenv("OPSPILOT_API_URL", "http://127.0.0.1:8000/api/v1")
API_KEY = os.getenv("OPSPILOT_API_KEY", "")
TIMEOUT = 60.0


def _headers() -> dict[str, str]:
    return {"X-API-Key": API_KEY} if API_KEY else {}


def _request(method: str, path: str, **kwargs):
    url = f"{API_BASE_URL}{path}"
    try:
        response = httpx.request(method, url, headers=_headers(), timeout=TIMEOUT, **kwargs)
    except httpx.HTTPError as exc:
        return None, f"Cannot reach API at {API_BASE_URL}: {exc}"
    if response.status_code >= 400:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        return None, f"API error {response.status_code}: {detail}"
    return response.json(), None


def get(path: str, params: dict | None = None):
    return _request("GET", path, params=params)


def post(path: str, json_body: dict | None = None):
    return _request("POST", path, json=json_body or {})
