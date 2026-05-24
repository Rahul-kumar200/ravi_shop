from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo import ReturnDocument

from database import clean_doc, clean_docs, get_collection, next_id
from deps import get_current_user, require_admin
from filters import filter_stock_rows
from schemas import StationeryCreate, StationeryItem, StationeryUpdate
import store

router = APIRouter(prefix="/stationery", tags=["stationery"])
collection = get_collection("stationery")


@router.get("", response_model=list[StationeryItem])
def list_stationery(
    _user: Annotated[dict, Depends(get_current_user)],
    items_left_below: Optional[int] = None,
    name_contains: Optional[str] = None,
    created_from: Optional[str] = None,
    created_to: Optional[str] = None,
    updated_from: Optional[str] = None,
    updated_to: Optional[str] = None,
) -> list[StationeryItem]:
    rows = filter_stock_rows(
        clean_docs(collection.find().sort("created_at", -1)),
        items_left_below=items_left_below,
        name_contains=name_contains,
        created_from=created_from,
        created_to=created_to,
        updated_from=updated_from,
        updated_to=updated_to,
    )
    return [StationeryItem.model_validate(r) for r in rows]


@router.post("", response_model=StationeryItem, status_code=status.HTTP_201_CREATED)
def create_stationery(
    body: StationeryCreate,
    _admin: Annotated[dict, Depends(require_admin)],
) -> StationeryItem:
    now = store.utc_now()
    row = {
        "id": next_id("stationery"),
        "name": body.name,
        "cost_price": body.cost_price,
        "selling_price": body.selling_price,
        "items_left": body.items_left,
        "created_at": now,
        "updated_at": now,
    }
    collection.insert_one(row)
    return StationeryItem.model_validate(row)


@router.put("/{item_id}", response_model=StationeryItem)
def update_stationery(
    item_id: int,
    body: StationeryUpdate,
    _admin: Annotated[dict, Depends(require_admin)],
) -> StationeryItem:
    update = body.model_dump(exclude_unset=True)
    update["updated_at"] = store.utc_now()
    row = clean_doc(
        collection.find_one_and_update(
            {"id": item_id},
            {"$set": update},
            return_document=ReturnDocument.AFTER,
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return StationeryItem.model_validate(row)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_stationery(
    item_id: int,
    _admin: Annotated[dict, Depends(require_admin)],
) -> None:
    result = collection.delete_one({"id": item_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Item not found")
