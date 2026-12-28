"""Transparent network health scoring."""

from __future__ import annotations

from typing import TypedDict


class HealthResult(TypedDict):
    score: float
    status: str
    contributions: dict[str, float]
    reasons: list[str]


def calculate_network_health(
    average_latency_ms: float | None,
    packet_loss_percent: float | None,
    throughput_mbps: float | None,
    availability_percent: float,
    latency_weight: float = 25.0,
    packet_loss_weight: float = 30.0,
    throughput_weight: float = 20.0,
    availability_weight: float = 25.0,
) -> HealthResult:
    weights = (
        latency_weight,
        packet_loss_weight,
        throughput_weight,
        availability_weight,
    )
    if any(weight < 0 for weight in weights):
        raise ValueError("Scoring weights cannot be negative.")
    if sum(weights) <= 0:
        raise ValueError("At least one scoring weight must be positive.")

    normalized_total = sum(weights)
    scale = 100.0 / normalized_total
    reasons: list[str] = []

    if average_latency_ms is None:
        latency_score = 0.0
        reasons.append("No latency measurement is available.")
    else:
        latency_ratio = max(0.0, min(1.0, 1.0 - (average_latency_ms - 50.0) / 250.0))
        latency_score = latency_weight * scale * latency_ratio
        if average_latency_ms > 150:
            reasons.append("Average latency exceeds 150 ms.")

    if packet_loss_percent is None:
        packet_score = 0.0
        reasons.append("No packet-loss measurement is available.")
    else:
        packet_ratio = max(0.0, min(1.0, 1.0 - (packet_loss_percent / 20.0)))
        packet_score = packet_loss_weight * scale * packet_ratio
        if packet_loss_percent > 3:
            reasons.append("Packet loss exceeds 3 percent.")
        elif packet_loss_percent > 1:
            reasons.append("Packet loss is in the warning range.")

    if throughput_mbps is None:
        throughput_score = 0.0
        reasons.append("No throughput measurement is available.")
    else:
        throughput_ratio = max(0.0, min(1.0, throughput_mbps / 100.0))
        throughput_score = throughput_weight * scale * throughput_ratio
        if throughput_mbps < 25:
            reasons.append("Throughput is below 25 Mbps.")

    availability_ratio = max(0.0, min(1.0, availability_percent / 100.0))
    availability_score = availability_weight * scale * availability_ratio
    if availability_percent < 75:
        reasons.append("Host availability is below 75 percent.")

    score = round(
        latency_score + packet_score + throughput_score + availability_score,
        2,
    )
    if score >= 90:
        status = "Excellent"
    elif score >= 75:
        status = "Good"
    elif score >= 50:
        status = "Moderate"
    elif score >= 25:
        status = "Poor"
    else:
        status = "Critical"

    if not reasons:
        reasons = ["All monitored network metrics are within normal ranges."]

    return HealthResult(
        score=score,
        status=status,
        contributions={
            "latency": round(latency_score, 2),
            "packet_loss": round(packet_score, 2),
            "throughput": round(throughput_score, 2),
            "availability": round(availability_score, 2),
        },
        reasons=reasons,
    )
