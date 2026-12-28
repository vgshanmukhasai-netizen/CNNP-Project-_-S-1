from unittest.mock import patch

import pytest

from monitoring.packet_loss import (
    calculate_packet_loss,
    classify_packet_loss,
    measure_packet_loss,
)


def test_calculate_packet_loss():
    assert calculate_packet_loss(4, 3) == 25.0
    assert calculate_packet_loss(4, 4) == 0.0
    assert calculate_packet_loss(4, 0) == 100.0


def test_calculate_packet_loss_rejects_invalid_counts():
    with pytest.raises(ValueError):
        calculate_packet_loss(0, 0)
    with pytest.raises(ValueError):
        calculate_packet_loss(4, 5)


def test_packet_loss_status_thresholds():
    assert classify_packet_loss(0.5) == "Good"
    assert classify_packet_loss(1.0) == "Good"
    assert classify_packet_loss(2.0) == "Warning"
    assert classify_packet_loss(3.0) == "Warning"
    assert classify_packet_loss(3.1) == "Critical"


@patch("monitoring.packet_loss.measure_latency")
def test_measure_packet_loss(mock_measure_latency):
    mock_measure_latency.return_value = {
        "host": "8.8.8.8",
        "resolved_address": "8.8.8.8",
        "packets_sent": 4,
        "packets_received": 3,
        "packet_loss_percent": 25.0,
        "average_latency_ms": 30.0,
        "minimum_latency_ms": 20.0,
        "maximum_latency_ms": 40.0,
        "individual_latencies_ms": [20.0, 30.0, 40.0],
        "error": None,
    }

    result = measure_packet_loss("8.8.8.8")

    assert result["packets_sent"] == 4
    assert result["packets_received"] == 3
    assert result["packets_failed"] == 1
    assert result["packet_loss_percent"] == 25.0
    assert result["status"] == "Critical"
