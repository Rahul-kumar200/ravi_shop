from datetime import timezone
from typing import Any, Iterable

from pymongo import ASCENDING, MongoClient, ReturnDocument
from pymongo.collection import Collection

from config import settings

client = MongoClient(settings.mongodb_uri, tz_aware=True, tzinfo=timezone.utc)
db = client[settings.mongodb_database]


def get_collection(name: str) -> Collection[dict[str, Any]]:
    return db[name]


def next_id(sequence_name: str) -> int:
    counter = db["_counters"].find_one_and_update(
        {"_id": sequence_name},
        {"$inc": {"value": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return int(counter["value"])


def clean_doc(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    if doc is None:
        return None
    doc.pop("_id", None)
    return doc


def clean_docs(docs: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    cleaned: list[dict[str, Any]] = []
    for doc in docs:
        doc.pop("_id", None)
        cleaned.append(doc)
    return cleaned


def ensure_indexes() -> None:
    for collection_name in ("stationery", "gifts", "rent", "dues"):
        get_collection(collection_name).create_index([("id", ASCENDING)], unique=True)

    get_collection("stationery").create_index([("name", ASCENDING)])
    get_collection("gifts").create_index([("name", ASCENDING)])
    get_collection("dues").create_index([("customer_name", ASCENDING)])
    get_collection("rent").create_index(
        [("shop_no", ASCENDING), ("shop_bill_month", ASCENDING)],
        unique=True,
    )


def close_mongo() -> None:
    client.close()
