import pytest

from monitoring.network_health import calculate_network_health


def test_network_health_excellent():
    result = calculate_network_health(
        average_latency_ms=20,
        packet_loss_percent=0,
        throughput_mbps=100,
        availability_percent=100,
    )
    assert result["score"] >= 90
    assert result["status"] == "Excellent"


def test_network_health_missing_metrics_is_penalized():
    result = calculate_network_health(
        average_latency_ms=None,
        packet_loss_percent=100,
        throughput_mbps=None,
        availability_percent=0,
    )
    assert result["score"] <= 25
    assert result["status"] in ("Poor", "Critical")
    assert result["reasons"]


def test_network_health_rejects_negative_weights():
    with pytest.raises(ValueError):
        calculate_network_health(
            50,
            0,
            100,
            100,
            latency_weight=-1,
        )
