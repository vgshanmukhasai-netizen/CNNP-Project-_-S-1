"""Alert collection API."""

from flask import Blueprint, current_app, jsonify


alerts_bp = Blueprint("alerts", __name__)


@alerts_bp.get("/api/alerts")
def get_alerts():
    database = current_app.extensions["mongo_database"]
    if database is None:
        return jsonify({"error": "MongoDB is unavailable."}), 503
    records = list(
        database["alerts"].find().sort("created_at", -1).limit(100)
    )
    for record in records:
        record["_id"] = str(record["_id"])
        if "host_id" in record and record["host_id"] is not None:
            record["host_id"] = str(record["host_id"])
    return jsonify(records)
