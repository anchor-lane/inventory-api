"""PostgreSQL through SQLAlchemy 2 (psycopg 3). Migrations live in migrations/ (Alembic)."""

from collections.abc import Iterator
from typing import Any

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


def sqlalchemy_url(url: str) -> str:
    """CloudNativePG hands out postgresql:// URIs; SQLAlchemy needs the psycopg 3 driver named."""
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url.removeprefix(prefix)
    return url


class Base(DeclarativeBase):
    """Declarative base for the models; Alembic compares migrations against its metadata."""


class Database:
    def __init__(self, url: str | None, **engine_options: Any) -> None:
        self.url = url
        if url is not None and url.startswith("postgresql"):
            # Fail fast when PostgreSQL is unreachable, so /readyz answers 503 within the probe.
            engine_options.setdefault("connect_args", {"connect_timeout": 2})
            engine_options.setdefault("pool_pre_ping", True)
        self.engine: Engine | None = create_engine(url, **engine_options) if url else None
        self._sessions = sessionmaker(self.engine, expire_on_commit=False)

    def ping(self) -> None:
        """Readiness check: raises when PostgreSQL does not answer."""
        if self.engine is None:
            return
        with self.engine.connect() as connection:
            connection.execute(text("SELECT 1"))

    def session(self) -> Iterator[Session]:
        with self._sessions() as session:
            yield session

    def close(self) -> None:
        if self.engine is not None:
            self.engine.dispose()
