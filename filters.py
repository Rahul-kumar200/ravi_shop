from datetime import date, datetime, timezone
from typing import Any, Optional


def _row_date_utc(dt: datetime) -> date:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).date()


def filter_stock_rows(
    rows: list[dict[str, Any]],
    *,
    items_left_below: Optional[int] = None,
    name_contains: Optional[str] = None,
    created_from: Optional[str] = None,
    created_to: Optional[str] = None,
    updated_from: Optional[str] = None,
    updated_to: Optional[str] = None,
) -> list[dict[str, Any]]:
    out = list(rows)

    if items_left_below is not None:
        out = [r for r in out if r["items_left"] < items_left_below]

    if name_contains:
        q = name_contains.strip().lower()
        if q:
            out = [r for r in out if q in r["name"].lower()]

    if created_from:
        d0 = date.fromisoformat(created_from)
        out = [r for r in out if _row_date_utc(r["created_at"]) >= d0]
    if created_to:
        d1 = date.fromisoformat(created_to)
        out = [r for r in out if _row_date_utc(r["created_at"]) <= d1]

    if updated_from:
        d0 = date.fromisoformat(updated_from)
        out = [r for r in out if _row_date_utc(r["updated_at"]) >= d0]
    if updated_to:
        d1 = date.fromisoformat(updated_to)
        out = [r for r in out if _row_date_utc(r["updated_at"]) <= d1]

    return out


def filter_rent_rows(
    rows: list[dict[str, Any]],
    *,
    shop_no: Optional[str] = None,
    status: Optional[str] = None,
) -> list[dict[str, Any]]:
    out = list(rows)
    if shop_no:
        q = shop_no.strip().lower()
        if q:
            out = [r for r in out if q in r["shop_no"].lower()]
    if status:
        s = status.strip().lower()
        if s in ("paid", "unpaid"):
            out = [r for r in out if r["status"] == s]
    return out


def filter_dues_rows(
    rows: list[dict[str, Any]],
    *,
    name_contains: Optional[str] = None,
    status: Optional[str] = None,
) -> list[dict[str, Any]]:
    out = list(rows)
    if name_contains:
        q = name_contains.strip().lower()
        if q:
            out = [
                r
                for r in out
                if q in r["customer_name"].lower()
                or q in (r.get("details") or "").lower()
            ]
    if status:
        s = status.strip().lower()
        if s in ("pending", "paid"):
            out = [r for r in out if r["status"] == s]
    return out
