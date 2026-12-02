"""Shared SQLAlchemy declarative base for all database models.

Layman summary:
    The common foundation that every database table class inherits from.

Technical details:
    Defines `Base(DeclarativeBase)` used by Alembic autogenerate and all
    ORM models in `app/database/models/`.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
