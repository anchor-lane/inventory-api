"""Environment variables from the service contract. Invalid values stop the process at startup."""

from typing import Literal

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings

from app.db import sqlalchemy_url

LogLevel = Literal["fatal", "error", "warn", "info", "debug", "trace", "silent"]


class Settings(BaseSettings):
    port: int = Field(default=8080, gt=0)
    log_level: LogLevel = "info"
    oidc_issuer_url: str
    oidc_audience: str = Field(min_length=1)
    # Absent when the chart runs with database.enabled=false.
    database_url: str | None = None

    @field_validator("oidc_issuer_url")
    @classmethod
    def _issuer(cls, value: str) -> str:
        AnyHttpUrl(value)  # validates; the issuer is compared as a plain string
        return value.rstrip("/")

    @field_validator("database_url")
    @classmethod
    def _database_url(cls, value: str | None) -> str | None:
        return sqlalchemy_url(value) if value else None
