"""MongoDB connection and persistent monitoring-data helpers."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from pymongo import ASCENDING, MongoClient
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError, ServerSelectionTimeoutError


DEFAULT_HOSTS = (
    ("Google DNS", "8.8.8.8"),
    ("Cloudflare DNS", "1.1.1.1"),
    ("Google", "google.com"),
    ("Cloudflare", "cloudflare.com"),
)


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(
        timespec="milliseconds"
    ).replace("+00:00", "Z")


def connect(
    mongo_uri: str,
    database_name: str,
    timeout_ms: int = 3000,
) -> tuple[MongoClient, Database]:
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=timeout_ms)
    database = client[database_name]
    client.admin.command("ping")
    return client, database


def initialize_database(
    mongo_uri: str,
    database_name: str,
) -> tuple[MongoClient | None, Database | None, str]:
    try:
        client, database = connect(mongo_uri, database_name)
    except (ServerSelectionTimeoutError, Exception) as exc:
        return None, None, f"MongoDB unavailable: {exc}"

    hosts = database["hosts"]
    hosts.create_index("address", unique=True)
    hosts.create_index("is_active")

    index_specs = (
        ("latency_records", [("host_id", ASCENDING), ("measured_at", ASCENDING)]),
        ("packet_loss_records", [("host_id", ASCENDING), ("measured_at", ASCENDING)]),
        ("throughput_records", [("measured_at", ASCENDING)]),
        ("availability_records", [("host_id", ASCENDING), ("checked_at", ASCENDING)]),
        ("alerts", [("created_at", ASCENDING)]),
        ("network_health_records", [("measured_at", ASCENDING)]),
    )
    for collection_name, keys in index_specs:
        database[collection_name].create_index(keys)

    timestamp = utc_timestamp()
    for name, address in DEFAULT_HOSTS:
        hosts.update_one(
            {"address": address},
            {
                "$setOnInsert": {
                    "name": name,
                    "address": address,
                    "is_active": True,
                    "last_status": None,
                    "last_success_at": None,
                    "last_failure_at": None,
                    "created_at": timestamp,
                    "updated_at": timestamp,
                }
            },
            upsert=True,
        )

    return client, database, "connected"


def serialize_host(document: dict[str, Any]) -> dict[str, Any]:
    document = dict(document)
    if "_id" in document:
        document["id"] = str(document.pop("_id"))
    return document


def get_hosts(database: Database) -> list[dict]:
    return [
        serialize_host(document)
        for document in database["hosts"].find().sort("_id", ASCENDING)
    ]


def get_host_by_address(database: Database, address: str) -> dict | None:
    document = database["hosts"].find_one({"address": address})
    return serialize_host(document) if document else None


def add_host(database: Database, name: str, address: str) -> dict:
    name = name.strip()
    address = address.strip()
    if not name:
        raise ValueError("Host name is required.")
    if not address:
        raise ValueError("Host address is required.")

    timestamp = utc_timestamp()
    document = {
        "name": name,
        "address": address,
        "is_active": True,
        "last_status": None,
        "last_success_at": None,
        "last_failure_at": None,
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    try:
        result = database["hosts"].insert_one(document)
    except DuplicateKeyError as exc:
        raise ValueError("Host address already exists.") from exc
    document["_id"] = result.inserted_id
    return serialize_host(document)


def remove_host(database: Database, host_id: str) -> bool:
    try:
        object_id = ObjectId(host_id)
    except Exception:
        return False
    result = database["hosts"].delete_one({"_id": object_id})
    return result.deleted_count > 0


def insert_latency(
    database: Database,
    host_id: str | None,
    packets_sent: int,
    packets_received: int,
    average_latency_ms: float | None,
    minimum_latency_ms: float | None,
    maximum_latency_ms: float | None,
) -> str:
    document = {
        "host_id": host_id,
        "packets_sent": packets_sent,
        "packets_received": packets_received,
        "average_latency_ms": average_latency_ms,
        "minimum_latency_ms": minimum_latency_ms,
        "maximum_latency_ms": maximum_latency_ms,
        "measured_at": utc_timestamp(),
    }
    result = database["latency_records"].insert_one(document)
    return str(result.inserted_id)


def insert_packet_loss(
    database: Database,
    host_id: str | None,
    packets_sent: int,
    packets_received: int,
    packet_loss_percent: float,
    status: str,
) -> str:
    document = {
        "host_id": host_id,
        "packets_sent": packets_sent,
        "packets_received": packets_received,
        "packet_loss_percent": packet_loss_percent,
        "status": status,
        "measured_at": utc_timestamp(),
    }
    result = database["packet_loss_records"].insert_one(document)
    return str(result.inserted_id)


def insert_throughput(
    database: Database,
    mode: str,
    download_mbps: float | None,
    upload_mbps: float | None,
    duration_seconds: float,
    bytes_transferred: int,
    host_id: str | None = None,
) -> str:
    document = {
        "host_id": host_id,
        "mode": mode,
        "download_mbps": download_mbps,
        "upload_mbps": upload_mbps,
        "duration_seconds": duration_seconds,
        "bytes_transferred": bytes_transferred,
        "measured_at": utc_timestamp(),
    }
    result = database["throughput_records"].insert_one(document)
    return str(result.inserted_id)


def update_host_availability(
    database: Database,
    host_id: str,
    status: str,
    resolved_address: str | None,
) -> None:
    timestamp = utc_timestamp()
    status = status.lower()
    try:
        object_id = ObjectId(host_id)
    except Exception:
        return

    update = {
        "$set": {"last_status": status, "updated_at": timestamp},
    }
    if status == "online":
        update["$set"]["last_success_at"] = timestamp
    elif status == "offline":
        update["$set"]["last_failure_at"] = timestamp

    database["hosts"].update_one({"_id": object_id}, update)
    database["availability_records"].insert_one(
        {
            "host_id": host_id,
            "status": status,
            "resolved_address": resolved_address,
            "checked_at": timestamp,
        }
    )


def insert_network_health(
    database: Database,
    host_id: str | None,
    score: float,
    status: str,
) -> str:
    document = {
        "host_id": host_id,
        "score": score,
        "status": status,
        "measured_at": utc_timestamp(),
    }
    result = database["network_health_records"].insert_one(document)
    return str(result.inserted_id)
