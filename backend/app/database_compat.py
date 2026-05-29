"""
Database compatibility layer.
Uses SQLite-compatible types when DATABASE_URL points to SQLite,
otherwise uses native PostgreSQL types.
"""
import os

DATABASE_URL = os.getenv("DATABASE_URL", "")
IS_SQLITE = "sqlite" in DATABASE_URL.lower()

if IS_SQLITE:
    from sqlalchemy import String
    from sqlalchemy.types import JSON, TypeDecorator
    import uuid

    class UUID(TypeDecorator):
        """SQLite-compatible UUID stored as 36-char string."""
        impl = String(36)
        cache_ok = True

        def __init__(self, as_uuid=False):
            self.as_uuid = as_uuid
            super().__init__()

        def process_bind_param(self, value, dialect):
            if value is None:
                return None
            if self.as_uuid and isinstance(value, uuid.UUID):
                return str(value)
            return str(value)

        def process_result_value(self, value, dialect):
            if value is None:
                return None
            if self.as_uuid:
                return uuid.UUID(value)
            return value

    JSONB = JSON

else:
    from sqlalchemy.dialects.postgresql import UUID, JSONB

__all__ = ["UUID", "JSONB", "IS_SQLITE"]
