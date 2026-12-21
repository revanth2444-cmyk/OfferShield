"""Liveness and database readiness endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db

router = APIRouter()


@router.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Return a basic service liveness status."""
    return {"status": "ok"}


@router.get("/health/ready", tags=["health"])
def database_readiness(session: Session = Depends(get_db)) -> dict[str, str]:
    """Check database connectivity without returning connection information."""
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None

    return {"status": "ok", "database": "ok"}