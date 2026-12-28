"""Phase 6 report API placeholder and MongoDB connectivity."""

from flask import Blueprint, jsonify


reports_bp = Blueprint("reports", __name__)


@reports_bp.get("/api/reports/status")
def report_status():
    return jsonify(
        {
            "status": "ready",
            "phase": 6,
            "message": "CSV export will be implemented in Phase 9.",
        }
    )
