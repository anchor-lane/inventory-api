"""Request and response bodies. JSON field names are camelCase, like the Node services."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from pydantic.alias_generators import to_camel


class ItemInput(BaseModel):
    """Request body for creating or renaming an item."""

    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] = (
        Field(description="Display name")
    )


class Item(BaseModel):
    """An item as returned by the API."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    id: str = Field(json_schema_extra={"format": "uuid"})
    name: str
    created_at: datetime
    updated_at: datetime
