"""Dashboard and core status routes."""

from flask import Blueprint, current_app, jsonify, render_template

from database.db import get_hosts


dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/api/health")
def health():
    database = current_app.extensions["mongo_database"]
    hosts = get_hosts(database) if database is not None else []
    return jsonify(
        {
            "status": "ok" if database is not None else "degraded",
            "service": "Network Observability Dashboard",
            "phase": 8,
            "database": "MongoDB",
            "database_status": current_app.extensions["mongo_status"],
            "monitored_host_count": len(hosts),
        }
    )


@dashboard_bp.get("/api/dashboard")
def dashboard():
    database = current_app.extensions["mongo_database"]
    if database is None:
        return jsonify({"error": "MongoDB is unavailable."}), 503

    hosts = get_hosts(database)
    online_count = sum(
        1 for host in hosts if host.get("last_status") == "online"
    )
    availability = (
        round((online_count / len(hosts)) * 100, 2) if hosts else 0.0
    )

    latest_latency = database["latency_records"].find_one(
        sort=[("measured_at", -1)]
    )
    latest_packet_loss = database["packet_loss_records"].find_one(
        sort=[("measured_at", -1)]
    )
    latest_throughput = database["throughput_records"].find_one(
        sort=[("measured_at", -1)]
    )

    return jsonify(
        {
            "total_hosts": len(hosts),
            "active_hosts": online_count,
            "availability_percent": availability,
            "average_latency_ms": (
                latest_latency.get("average_latency_ms")
                if latest_latency else None
            ),
            "packet_loss_percent": (
                latest_packet_loss.get("packet_loss_percent")
                if latest_packet_loss else None
            ),
            "packet_loss_status": (
                latest_packet_loss.get("status")
                if latest_packet_loss else None
            ),
            "throughput_mbps": (
                latest_throughput.get("upload_mbps")
                if latest_throughput else None
            ),
            "database_status": current_app.extensions["mongo_status"],
        }
    )


@dashboard_bp.get("/")
def index():
    return render_template("index.html")
