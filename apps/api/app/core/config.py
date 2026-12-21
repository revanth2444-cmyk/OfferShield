"""Environment-based application configuration."""

import os
from dataclasses import dataclass, field
import re

from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError


class DatabaseConfigurationError(RuntimeError):
    """Raised when database connection configuration is missing or invalid."""


class GeminiConfigurationError(RuntimeError):
    """Raised without exposing secret values when Gemini config is unavailable."""


@dataclass(frozen=True, repr=False)
class GeminiSettings:
    api_key: str = field(repr=False)
    model: str


DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"


def get_gemini_settings() -> GeminiSettings:
    """Read backend-only Gemini settings and return safe generic errors."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    model = os.environ.get("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
    if not api_key or not model or not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", model):
        raise GeminiConfigurationError("Gemini analysis is unavailable.")
    return GeminiSettings(api_key=api_key, model=model)


def get_database_url() -> URL:
    """Return the PostgreSQL URL without exposing its value in errors."""
    raw_url = os.environ.get("DATABASE_URL", "").strip()
    if not raw_url:
        raise DatabaseConfigurationError("Database configuration is unavailable.")

    try:
        url = make_url(raw_url)
    except (ArgumentError, TypeError, ValueError):
        raise DatabaseConfigurationError("Database configuration is unavailable.") from None

    if url.drivername != "postgresql+psycopg" or not url.host or not url.database or not url.username:
        raise DatabaseConfigurationError("Database configuration is unavailable.")

    return url
