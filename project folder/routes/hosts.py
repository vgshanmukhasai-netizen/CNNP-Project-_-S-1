"""Monitored host CRUD API routes."""

from flask import Blueprint, current_app, jsonify, request

from database.db import add_host, get_hosts, remove_host
from monitoring.latency import validate_host


hosts_bp = Blueprint("hosts", __name__)


def mongo_database_or_error():
    database = current_app.extensions["mongo_database"]
    if database is None:
        return None, (
            jsonify(
                {
                    "error": "MongoDB is unavailable.",
                    "database_status": current_app.extensions["mongo_status"],
                }
            ),
            503,
        )
    return database, None


@hosts_bp.get("/api/hosts")
def get_hosts_api():
    database, error = mongo_database_or_error()
    if error:
        return error
    return jsonify(get_hosts(database))


@hosts_bp.post("/api/hosts")
def add_host_api():
    database, error = mongo_database_or_error()
    if error:
        return error

    payload = request.get_json(silent=True) or {}
    address = str(payload.get("address", "")).strip()
    try:
        address = validate_host(address)
        host = add_host(
            database,
            str(payload.get("name", "")).strip(),
            address,
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(host), 201


@hosts_bp.delete("/api/hosts/<host_id>")
def delete_host_api(host_id):
    database, error = mongo_database_or_error()
    if error:
        return error
    if not remove_host(database, host_id):
        return jsonify({"error": "Host not found."}), 404
    return jsonify({"deleted": True, "id": host_id})
