"""Example resource. Replace it with your own."""

from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import require_role
from app.items.models import ItemRow
from app.items.schemas import Item, ItemInput
from app.service import Roles


def _session(request: Request):
    yield from request.app.state.db.session()


DbSession = Annotated[Session, Depends(_session)]
_not_found = {404: {"description": "Not found"}}

router = APIRouter(
    prefix="/items",
    tags=["items"],
    responses={
        401: {"description": "Missing or invalid token"},
        403: {"description": "Token lacks the required role"},
    },
)
can_read = [Depends(require_role(Roles.read))]
can_write = [Depends(require_role(Roles.write))]


@router.get(
    "", operation_id="listItems", dependencies=can_read, response_description="Items, oldest first"
)
def list_items(db: DbSession) -> list[Item]:
    rows: Sequence[ItemRow] = db.scalars(
        select(ItemRow).order_by(ItemRow.created_at).limit(100)
    ).all()
    return [Item.model_validate(row) for row in rows]


@router.get(
    "/{id}",
    operation_id="getItem",
    dependencies=can_read,
    response_description="The item",
    responses=_not_found,
)
def get_item(id: str, db: DbSession) -> Item:
    return Item.model_validate(_find(db, id))


@router.post(
    "",
    operation_id="createItem",
    dependencies=can_write,
    status_code=status.HTTP_201_CREATED,
    response_description="Created",
)
def create_item(body: ItemInput, db: DbSession) -> Item:
    row = ItemRow(name=body.name)
    db.add(row)
    db.commit()
    return Item.model_validate(row)


@router.put(
    "/{id}",
    operation_id="updateItem",
    dependencies=can_write,
    response_description="Updated",
    responses=_not_found,
)
def update_item(id: str, body: ItemInput, db: DbSession) -> Item:
    row = _find(db, id)
    row.name = body.name
    db.commit()
    return Item.model_validate(row)


@router.delete(
    "/{id}",
    operation_id="deleteItem",
    dependencies=can_write,
    status_code=status.HTTP_204_NO_CONTENT,
    response_description="Deleted",
    responses=_not_found,
)
def delete_item(id: str, db: DbSession) -> Response:
    db.delete(_find(db, id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _find(db: Session, id: str) -> ItemRow:
    row = db.get(ItemRow, id)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Item {id} not found")
    return row
