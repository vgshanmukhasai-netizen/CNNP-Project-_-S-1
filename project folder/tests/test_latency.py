from unittest.mock import patch

import pytest

from monitoring.latency import measure_latency, validate_host


def test_validate_host_accepts_ip_and_domain():
    assert validate_host("8.8.8.8") == "8.8.8.8"
    assert validate_host("google.com") == "google.com"


def test_validate_host_rejects_invalid_input():
    with pytest.raises(ValueError):
        validate_host("bad host")


@patch("monitoring.latency.subprocess.run")
def test_measure_latency_uses_reply_statistics(mock_run):
    mock_run.return_value.returncode = 0
    mock_run.return_value.stdout = (
        "Pinging 8.8.8.8 with 32 bytes of data:\n"
        "Reply from 8.8.8.8: bytes=32 time=20ms TTL=118\n"
        "Reply from 8.8.8.8: bytes=32 time=30ms TTL=118\n"
        "Request timed out.\n"
        "Reply from 8.8.8.8: bytes=32 time=40ms TTL=118\n"
        "\nPacket: Sent = 4, Received = 3, Lost = 1 (25% loss)"
    )
    mock_run.return_value.stderr = ""

    result = measure_latency("8.8.8.8", count=4)

    assert result["packets_sent"] == 4
    assert result["packets_received"] == 3
    assert result["packet_loss_percent"] == 25.0
    assert result["average_latency_ms"] == 30.0
    assert result["minimum_latency_ms"] == 20.0
    assert result["maximum_latency_ms"] == 40.0
    assert result["individual_latencies_ms"] == [20.0, 30.0, 40.0]
