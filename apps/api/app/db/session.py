"""Centralized SQLAlchemy engine and request-scoped session dependency."""

from collections.abc import Generator
from functools import lru_cache

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import DatabaseConfigurationError, get_database_url


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Create the shared engine lazily, so liveness works without DB config."""
    return create_engine(get_database_url(), pool_pre_ping=True)


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    """Return the centralized session factory."""
    return sessionmaker(bind=get_engine(), autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    """Yield one database session per request and always close it."""
    try:
        session = get_session_factory()()
    except (DatabaseConfigurationError, SQLAlchemyError, ImportError):
        raise HTTPException(status_code=503, detail="Database unavailable") from None

    try:
        yield session
    finally:
        session.close()