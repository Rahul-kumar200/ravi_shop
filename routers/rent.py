from datetime import datetime, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from database import clean_doc, clean_docs, get_collection, next_id
from deps import get_current_user, require_admin
from filters import filter_rent_rows
from schemas import RentCreate, RentRecord, RentUpdate
import store

router = APIRouter(prefix="/rent", tags=["rent"])
collection = get_collection("rent")


def _ensure_curr_gte_prev(prev: float, curr: float) -> None:
    if curr < prev:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current units must be greater than or equal to previous units",
        )


def _rent_row_year_month(row: dict) -> tuple[int, int]:
    return store.rent_year_month(row["shop_bill_month"])


def _duplicate_shop_month(
    shop_no: str,
    shop_bill_month: object,
    *,
    exclude_id: int | None = None,
) -> bool:
    ym = store.rent_year_month(shop_bill_month)  # type: ignore[arg-type]
    for r in collection.find({"shop_no": shop_no}):
        if exclude_id is not None and r["id"] == exclude_id:
            continue
        if r["shop_no"] == shop_no and _rent_row_year_month(r) == ym:
            return True
    return False


def _ensure_shop_rent_for_current_month() -> None:
    now = datetime.now(timezone.utc)
    target_start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)

    for shop_no in collection.distinct("shop_no"):
        has_month = collection.find_one(
            {"shop_no": shop_no, "shop_bill_month": target_start}
        )
        if has_month:
            continue

        template = collection.find_one({"shop_no": shop_no}, sort=[("shop_bill_month", -1)])
        if template is None:
            continue

        row = {
            "id": next_id("rent"),
            "shop_no": template["shop_no"],
            "monthly_price": template["monthly_price"],
            "name": template["name"],
            "customer_mobile": template["customer_mobile"],
            "electricity_prev_units": template["electricity_prev_units"],
            "electricity_curr_units": template["electricity_curr_units"],
            "electricity_per_unit": template["electricity_per_unit"],
            "status": "unpaid",
            "shop_bill_month": target_start,
            "bill_date": target_start,
        }
        try:
            collection.insert_one(row)
        except DuplicateKeyError:
            pass


@router.get("", response_model=list[RentRecord])
def list_rent(
    _user: Annotated[dict, Depends(get_current_user)],
    shop_no: Optional[str] = None,
    status: Optional[str] = None,
) -> list[RentRecord]:
    _ensure_shop_rent_for_current_month()
    rows = filter_rent_rows(clean_docs(collection.find()), shop_no=shop_no, status=status)
    rows.sort(key=lambda r: (r["shop_bill_month"], r["shop_no"]), reverse=True)
    return [RentRecord.model_validate(r) for r in rows]


@router.post("", response_model=RentRecord, status_code=status.HTTP_201_CREATED)
def create_rent(
    body: RentCreate,
    _admin: Annotated[dict, Depends(require_admin)],
) -> RentRecord:
    month_start = store.normalize_shop_bill_month(body.shop_bill_month)
    sn = body.shop_no.strip()
    if _duplicate_shop_month(sn, month_start):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A record already exists for this shop and bill month",
        )
    bill_date = body.bill_date if body.bill_date is not None else month_start
    row = {
        "id": next_id("rent"),
        "shop_no": sn,
        "monthly_price": body.monthly_price,
        "name": body.name.strip(),
        "customer_mobile": body.customer_mobile.strip(),
        "electricity_prev_units": body.electricity_prev_units,
        "electricity_curr_units": body.electricity_curr_units,
        "electricity_per_unit": body.electricity_per_unit,
        "status": body.status.value,
        "shop_bill_month": month_start,
        "bill_date": bill_date,
    }
    try:
        collection.insert_one(row)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A record already exists for this shop and bill month",
        ) from None
    return RentRecord.model_validate(row)


@router.put("/{rent_id}", response_model=RentRecord)
def update_rent(
    rent_id: int,
    body: RentUpdate,
    _admin: Annotated[dict, Depends(require_admin)],
) -> RentRecord:
    current = clean_doc(collection.find_one({"id": rent_id}))
    if current is None:
        raise HTTPException(status_code=404, detail="Record not found")

    update = body.model_dump(exclude_unset=True)
    if "shop_no" in update and update["shop_no"] is not None:
        update["shop_no"] = update["shop_no"].strip()
    if "name" in update and update["name"] is not None:
        update["name"] = update["name"].strip()
    if "customer_mobile" in update and update["customer_mobile"] is not None:
        update["customer_mobile"] = update["customer_mobile"].strip()
    if "status" in update and update["status"] is not None:
        update["status"] = update["status"].value
    if "shop_bill_month" in update and update["shop_bill_month"] is not None:
        update["shop_bill_month"] = store.normalize_shop_bill_month(
            update["shop_bill_month"]
        )

    candidate = {**current, **update}
    if _duplicate_shop_month(
        candidate["shop_no"],
        candidate["shop_bill_month"],
        exclude_id=rent_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Another record already exists for this shop and bill month",
        )
    _ensure_curr_gte_prev(
        float(candidate["electricity_prev_units"]),
        float(candidate["electricity_curr_units"]),
    )

    try:
        row = clean_doc(
            collection.find_one_and_update(
                {"id": rent_id},
                {"$set": update},
                return_document=ReturnDocument.AFTER,
            )
        )
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Another record already exists for this shop and bill month",
        ) from None
    if row is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return RentRecord.model_validate(row)


@router.delete("/{rent_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rent(
    rent_id: int,
    _admin: Annotated[dict, Depends(require_admin)],
) -> None:
    result = collection.delete_one({"id": rent_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Record not found")
