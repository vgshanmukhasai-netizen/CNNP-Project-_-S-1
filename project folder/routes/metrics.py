"""Latency, packet-loss, throughput, and availability APIs."""

from flask import Blueprint, current_app, jsonify, request
from datetime import datetime, timedelta, timezone

from database.db import (
    get_host_by_address,
    insert_latency,
    insert_packet_loss,
    insert_throughput,
    update_host_availability,
)
from monitoring.latency import measure_latency
from monitoring.packet_loss import measure_packet_loss
from monitoring.throughput import (
    measure_iperf3_throughput,
    measure_socket_throughput,
)
from database.db import insert_network_health
from monitoring.network_health import calculate_network_health
from services.alert_service import create_alert


metrics_bp = Blueprint("metrics", __name__)


def mongo_database():
    return current_app.extensions["mongo_database"]


@metrics_bp.get("/api/metrics/latency")
def latency_get():
    host = request.args.get("host", "").strip()
    count = request.args.get("count", "4", type=int)
    timeout_ms = request.args.get("timeout_ms", "1000", type=int)
    if not host:
        return jsonify({"error": "Missing required host parameter."}), 400

    try:
        result = measure_latency(host, count=count, timeout_ms=timeout_ms)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    database = mongo_database()
    if database is not None:
        host_document = get_host_by_address(database, host)
        host_id = host_document["id"] if host_document else None
        insert_latency(
            database,
            host_id,
            result["packets_sent"],
            result["packets_received"],
            result["average_latency_ms"],
            result["minimum_latency_ms"],
            result["maximum_latency_ms"],
        )
        if host_id:
            update_host_availability(
                database,
                host_id,
                "online" if result["packets_received"] > 0 else "offline",
                result["resolved_address"],
            )
            if result["average_latency_ms"] is not None and result["average_latency_ms"] > 150:
                create_alert(
                    database,
                    f"latency:{host_id}",
                    "Latency",
                    "Warning",
                    "Average latency exceeded 150 ms.",
                    host_id,
                    result["average_latency_ms"],
                )
            if result["packets_received"] == 0:
                create_alert(
                    database,
                    f"host-offline:{host_id}",
                    "Availability",
                    "Critical",
                    "The monitored host is unreachable.",
                    host_id,
                    0.0,
                )
    return jsonify(result)


@metrics_bp.get("/api/metrics/packet-loss")
def packet_loss_get():
    host = request.args.get("host", "").strip()
    count = request.args.get("count", "4", type=int)
    timeout_ms = request.args.get("timeout_ms", "1000", type=int)
    warning = request.args.get(
        "warning_threshold",
        current_app.config["PACKET_LOSS_WARNING_PERCENT"],
        type=float,
    )
    critical = request.args.get(
        "critical_threshold",
        current_app.config["PACKET_LOSS_CRITICAL_PERCENT"],
        type=float,
    )
    if not host:
        return jsonify({"error": "Missing required host parameter."}), 400

    try:
        result = measure_packet_loss(
            host,
            count=count,
            timeout_ms=timeout_ms,
            warning_threshold_percent=warning,
            critical_threshold_percent=critical,
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    database = mongo_database()
    if database is not None:
        host_document = get_host_by_address(database, host)
        host_id = host_document["id"] if host_document else None
        if host_id:
            insert_packet_loss(
                database,
                host_id,
                result["packets_sent"],
                result["packets_received"],
                result["packet_loss_percent"],
                result["status"],
            )

            if result["packet_loss_percent"] > 3:
                create_alert(
                    database,
                    f"packet-loss:{host_id}",
                    "Packet Loss",
                    "Critical",
                    "Packet loss exceeded the critical threshold.",
                    host_id,
                    result["packet_loss_percent"],
                )
            elif result["packet_loss_percent"] > 1:
                create_alert(
                    database,
                    f"packet-loss-warning:{host_id}",
                    "Packet Loss",
                    "Warning",
                    "Packet loss entered the warning range.",
                    host_id,
                    result["packet_loss_percent"],
                )
    return jsonify(result)


@metrics_bp.post("/api/throughput/test")
def throughput_test():
    payload = request.get_json(silent=True) or {}
    mode = str(payload.get("mode", "local")).strip().lower()
    try:
        duration = float(payload.get("duration_seconds", 1))
        if mode == "iperf3":
            result = measure_iperf3_throughput(
                str(payload.get("server", "")).strip(),
                duration_seconds=duration,
            )
        elif mode == "local":
            result = measure_socket_throughput(duration_seconds=duration)
        else:
            return jsonify({"error": "Mode must be 'local' or 'iperf3'."}), 400
    except (TypeError, ValueError, RuntimeError) as exc:
        return jsonify({"error": str(exc)}), 400

    database = mongo_database()
    if database is not None:
        insert_throughput(
            database,
            result["mode"],
            result["download_mbps"],
            result["upload_mbps"],
            result["duration_seconds"],
            result["bytes_transferred"],
        )
        upload = result["upload_mbps"]
        if upload is not None and upload < 25:
            create_alert(
                database,
                "throughput-low",
                "Throughput",
                "Warning",
                "Throughput fell below 25 Mbps.",
                metric_value=upload,
            )
    return jsonify(result)


@metrics_bp.get("/api/availability")
def availability_get():
    database = mongo_database()
    if database is None:
        return jsonify({"error": "MongoDB is unavailable."}), 503
    records = list(
        database["availability_records"]
        .find()
        .sort("checked_at", -1)
        .limit(100)
    )
    for record in records:
        record["_id"] = str(record["_id"])
    return jsonify(records)


@metrics_bp.get("/api/metrics/history")
def metrics_history():
    database = mongo_database()
    if database is None:
        return jsonify({"error": "MongoDB is unavailable."}), 503

    range_map = {
        "15m": timedelta(minutes=15),
        "1h": timedelta(hours=1),
        "24h": timedelta(hours=24),
        "7d": timedelta(days=7),
    }
    selected = request.args.get("range", "1h").strip().lower()
    if selected not in range_map:
        return jsonify(
            {"error": "Range must be one of: 15m, 1h, 24h, 7d."}
        ), 400

    cutoff = (
        datetime.now(timezone.utc) - range_map[selected]
    ).isoformat(timespec="milliseconds").replace("+00:00", "Z")

    latency = list(
        database["latency_records"]
        .find({"measured_at": {"$gte": cutoff}})
        .sort("measured_at", 1)
        .limit(1000)
    )
    packet_loss = list(
        database["packet_loss_records"]
        .find({"measured_at": {"$gte": cutoff}})
        .sort("measured_at", 1)
        .limit(1000)
    )
    throughput = list(
        database["throughput_records"]
        .find({"measured_at": {"$gte": cutoff}})
        .sort("measured_at", 1)
        .limit(1000)
    )

    for collection in (latency, packet_loss, throughput):
        for record in collection:
            record["_id"] = str(record["_id"])

    return jsonify(
        {
            "range": selected,
            "latency": latency,
            "packet_loss": packet_loss,
            "throughput": throughput,
        }
    )


@metrics_bp.get("/api/network-health")
def network_health_get():
    database = mongo_database()
    if database is None:
        return jsonify({"error": "MongoDB is unavailable."}), 503

    hosts = list(database["hosts"].find({"is_active": True}))
    online_count = sum(
        1 for host in hosts if host.get("last_status") == "online"
    )
    availability = (
        (online_count / len(hosts)) * 100 if hosts else 0.0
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

    result = calculate_network_health(
        latest_latency.get("average_latency_ms") if latest_latency else None,
        latest_packet_loss.get("packet_loss_percent") if latest_packet_loss else None,
        latest_throughput.get("upload_mbps") if latest_throughput else None,
        availability,
    )
    insert_network_health(
        database,
        None,
        result["score"],
        result["status"],
    )

    if result["status"] == "Critical":
        create_alert(
            database,
            "network-health-critical",
            "Network Health",
            "Critical",
            "Overall network health is critical.",
            metric_value=result["score"],
        )

    return jsonify(
        {
            **result,
            "availability_percent": round(availability, 2),
        }
    )
