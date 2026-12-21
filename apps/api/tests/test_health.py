"""Unit tests for liveness and database readiness behavior."""

from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.sql.elements import TextClause

from app.db.session import get_db, get_engine, get_session_factory
from app.main import app


def test_health_endpoint_preserves_existing_response() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_executes_select_one(monkeypatch) -> None:
    class FakeSession:
        def execute(self, statement: TextClause) -> None:
            assert str(statement) == "SELECT 1"

        def close(self) -> None:
            pass

    def override_get_db() -> Generator[FakeSession, None, None]:
        yield FakeSession()

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)
    with TestClient(app) as client:
        response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_readiness_returns_generic_failure_for_database_error(monkeypatch) -> None:
    class FailingSession:
        def execute(self, statement: TextClause) -> None:
            raise SQLAlchemyError("secret connection details")

        def close(self) -> None:
            pass

    def override_get_db() -> Generator[FailingSession, None, None]:
        yield FailingSession()

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)
    with TestClient(app) as client:
        response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
    assert "secret connection details" not in response.text


def test_readiness_returns_generic_failure_without_database_configuration(monkeypatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    get_session_factory.cache_clear()
    get_engine.cache_clear()

    with TestClient(app) as client:
        response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
    assert "DATABASE_URL" not in response.text