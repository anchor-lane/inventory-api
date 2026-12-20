"""Alembic environment: migrates the database named by DATABASE_URL to the models' schema.

In Kubernetes the chart's `migrate` init container runs `python -m alembic upgrade head`
before each new version starts.
"""

import os

from alembic import context
from sqlalchemy import Connection, create_engine, text

from app.db import Base, sqlalchemy_url
from app.items import models  # noqa: F401  # registers the tables on Base.metadata
from app.log import configure_logging

# Any fixed number: replicas that start together run their migrations one after the other.
_MIGRATION_LOCK = 72_416_001

target_metadata = Base.metadata


def database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL is not set")
    return sqlalchemy_url(url)


def migrate(connection: Connection) -> None:
    postgres = connection.dialect.name == "postgresql"
    if postgres:
        # Session-level lock; commit so Alembic runs the migrations in a transaction of its own.
        connection.execute(text("SELECT pg_advisory_lock(:id)"), {"id": _MIGRATION_LOCK})
        connection.commit()
    try:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    finally:
        if postgres:
            connection.execute(text("SELECT pg_advisory_unlock(:id)"), {"id": _MIGRATION_LOCK})
            connection.commit()


if context.is_offline_mode():  # alembic upgrade head --sql: print the SQL instead
    context.configure(url=database_url(), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
elif (connection := context.config.attributes.get("connection")) is not None:
    migrate(connection)  # tests pass an open connection
else:
    configure_logging(os.environ.get("LOG_LEVEL", "info"))
    with create_engine(database_url()).connect() as connection:
        migrate(connection)
