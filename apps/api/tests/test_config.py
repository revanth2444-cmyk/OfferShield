"""Unit tests for safe database configuration validation."""

import pytest

from app.core.config import DatabaseConfigurationError, get_database_url


def test_database_url_requires_environment_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(DatabaseConfigurationError, match="Database configuration is unavailable"):
        get_database_url()


def test_database_url_accepts_psycopg_postgresql_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://offershield_app:example@127.0.0.1:5432/offershield",
    )

    url = get_database_url()

    assert url.drivername == "postgresql+psycopg"
    assert url.username == "offershield_app"
    assert url.database == "offershield"


def test_database_url_rejects_other_drivers_without_echoing_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret_marker = "must-not-appear-in-errors"
    monkeypatch.setenv("DATABASE_URL", f"postgresql://user:{secret_marker}@localhost/db")

    with pytest.raises(DatabaseConfigurationError) as error:
        get_database_url()

    assert secret_marker not in str(error.value)