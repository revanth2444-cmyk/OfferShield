"""Shared SQLAlchemy declarative base. Domain models are added separately."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base metadata for application models and Alembic migrations."""