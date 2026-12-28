"""State-based MongoDB alert detection with cooldowns."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from pymongo.database import Database


ALERT_COOLDOWN_MINUTES = 10


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(
        timespec="milliseconds"
    ).replace("+00:00", "Z")


def create_alert(
    database: Database,
    alert_key: str,
    alert_type: str,
    severity: str,
    description: str,
    host_id: str | None = None,
    metric_value: float | None = None,
    cooldown_minutes: int = ALERT_COOLDOWN_MINUTES,
) -> dict[str, Any] | None:
    cutoff = (
        datetime.now(timezone.utc) - timedelta(minutes=cooldown_minutes)
    ).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    existing = database["alerts"].find_one(
        {
            "alert_key": alert_key,
            "resolved": False,
            "created_at": {"$gte": cutoff},
        }
    )
    if existing:
        return None

    document = {
        "alert_key": alert_key,
        "alert_type": alert_type,
        "severity": severity,
        "description": description,
        "host_id": host_id,
        "metric_value": metric_value,
        "created_at": utc_timestamp(),
        "resolved": False,
    }
    result = database["alerts"].insert_one(document)
    document["_id"] = str(result.inserted_id)
    return document


def resolve_alerts(database: Database, alert_keys: list[str]) -> None:
    if not alert_keys:
        return
    database["alerts"].update_many(
        {"alert_key": {"$in": alert_keys}, "resolved": False},
        {"$set": {"resolved": True, "resolved_at": utc_timestamp()}},
    )
