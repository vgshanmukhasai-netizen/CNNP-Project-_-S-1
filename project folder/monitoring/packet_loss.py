"""Packet-loss calculation and threshold classification."""

from __future__ import annotations

from typing import TypedDict

from monitoring.latency import LatencyResult, measure_latency


class PacketLossResult(TypedDict):
    host: str
    resolved_address: str | None
    packets_sent: int
    packets_received: int
    packets_failed: int
    packet_loss_percent: float
    status: str
    warning_threshold_percent: float
    critical_threshold_percent: float
    error: str | None


def calculate_packet_loss(
    packets_sent: int,
    packets_received: int,
) -> float:
    """Apply packet-loss formula using actual sent and received packet counts."""
    if packets_sent < 1:
        raise ValueError("Packets sent must be at least 1.")
    if packets_received < 0:
        raise ValueError("Packets received cannot be negative.")
    if packets_received > packets_sent:
        raise ValueError("Packets received cannot exceed packets sent.")

    packet_loss = ((packets_sent - packets_received) / packets_sent) * 100.0
    return round(packet_loss, 2)


def classify_packet_loss(
    packet_loss_percent: float,
    warning_threshold_percent: float = 1.0,
    critical_threshold_percent: float = 3.0,
) -> str:
    """Classify packet loss as Good, Warning, or Critical."""
    if (
        warning_threshold_percent < 0
        or critical_threshold_percent < 0
        or critical_threshold_percent < warning_threshold_percent
    ):
        raise ValueError("Threshold values must be valid and critical >= warning.")
    if packet_loss_percent < 0 or packet_loss_percent > 100:
        raise ValueError("Packet loss must be between 0 and 100 percent.")

    if packet_loss_percent <= warning_threshold_percent:
        return "Good"
    if packet_loss_percent <= critical_threshold_percent:
        return "Warning"
    return "Critical"


def measure_packet_loss(
    host: str,
    count: int = 4,
    timeout_ms: int = 1000,
    warning_threshold_percent: float = 1.0,
    critical_threshold_percent: float = 3.0,
) -> PacketLossResult:
    """Measure real ICMP packet counts and classify the result."""
    latency_result: LatencyResult = measure_latency(
        host,
        count=count,
        timeout_ms=timeout_ms,
    )
    packets_sent = latency_result["packets_sent"]
    packets_received = latency_result["packets_received"]
    packets_failed = packets_sent - packets_received
    packet_loss_percent = calculate_packet_loss(
        packets_sent,
        packets_received,
    )

    return PacketLossResult(
        host=latency_result["host"],
        resolved_address=latency_result["resolved_address"],
        packets_sent=packets_sent,
        packets_received=packets_received,
        packets_failed=packets_failed,
        packet_loss_percent=packet_loss_percent,
        status=classify_packet_loss(
            packet_loss_percent,
            warning_threshold_percent,
            critical_threshold_percent,
        ),
        warning_threshold_percent=warning_threshold_percent,
        critical_threshold_percent=critical_threshold_percent,
        error=latency_result["error"],
    )
