"""The Alembic migrations create exactly the schema the models describe."""

from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine

from app.db import Base
from app.items import models  # noqa: F401  # registers the tables

ROOT = Path(__file__).parent.parent


def test_migrations_match_the_models() -> None:
    engine = create_engine("sqlite://")
    with engine.connect() as connection:
        config = Config(ROOT / "alembic.ini")
        config.attributes["connection"] = connection
        command.upgrade(config, "head")

        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
        assert diff == [], (
            "models changed without a migration: uv run alembic revision --autogenerate"
        )
