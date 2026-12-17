"""Authentication and authorization utilities."""

import hashlib
import hmac
import secrets

from fastapi import Header

from app.core.config import settings
from app.core.exceptions import OpsPilotError


class UnauthorizedError(OpsPilotError):
    status_code = 401
    error_code = "unauthorized"


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """Enforce an API key only when API_KEY is configured."""
    expected = settings.api_key
    if not expected:
        return
    if not x_api_key or not hmac.compare_digest(x_api_key, expected):
        raise UnauthorizedError("Missing or invalid X-API-Key header.")


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash a password with PBKDF2-HMAC-SHA256 using a random salt."""
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, _ = stored_hash.split("$", 1)
    except ValueError:
        return False
    return hmac.compare_digest(hash_password(password, salt), stored_hash)
