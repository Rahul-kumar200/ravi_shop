from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo import ReturnDocument

from database import clean_doc, clean_docs, get_collection, next_id
from deps import get_current_user, require_admin
from filters import filter_dues_rows
from schemas import DueCreate, DueRecord, DueUpdate
import store

router = APIRouter(prefix="/dues", tags=["dues"])
collection = get_collection("dues")


@router.get("", response_model=list[DueRecord])
def list_dues(
    _user: Annotated[dict, Depends(get_current_user)],
    name_contains: Optional[str] = None,
    status: Optional[str] = None,
) -> list[DueRecord]:
    rows = filter_dues_rows(
        clean_docs(collection.find().sort("created_at", -1)),
        name_contains=name_contains,
        status=status,
    )
    return [DueRecord.model_validate(r) for r in rows]


@router.post("", response_model=DueRecord, status_code=status.HTTP_201_CREATED)
def create_due(
    body: DueCreate,
    _admin: Annotated[dict, Depends(require_admin)],
) -> DueRecord:
    now = store.utc_now()
    row = {
        "id": next_id("dues"),
        "customer_name": body.customer_name.strip(),
        "details": body.details.strip(),
        "contact_number": body.contact_number.strip(),
        "amount": body.amount,
        "status": body.status.value,
        "created_at": now,
        "updated_at": now,
    }
    collection.insert_one(row)
    return DueRecord.model_validate(row)


@router.put("/{due_id}", response_model=DueRecord)
def update_due(
    due_id: int,
    body: DueUpdate,
    _admin: Annotated[dict, Depends(require_admin)],
) -> DueRecord:
    update = body.model_dump(exclude_unset=True)
    if "customer_name" in update and update["customer_name"] is not None:
        update["customer_name"] = update["customer_name"].strip()
    if "details" in update and update["details"] is not None:
        update["details"] = update["details"].strip()
    if "contact_number" in update and update["contact_number"] is not None:
        update["contact_number"] = update["contact_number"].strip()
    if "status" in update and update["status"] is not None:
        update["status"] = update["status"].value
    update["updated_at"] = store.utc_now()
    row = clean_doc(
        collection.find_one_and_update(
            {"id": due_id},
            {"$set": update},
            return_document=ReturnDocument.AFTER,
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return DueRecord.model_validate(row)


@router.delete("/{due_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_due(
    due_id: int,
    _admin: Annotated[dict, Depends(require_admin)],
) -> None:
    result = collection.delete_one({"id": due_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Record not found")
