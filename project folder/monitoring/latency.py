"""ICMP ping latency and packet-loss measurements for Windows 11."""

from __future__ import annotations

import ipaddress
import re
import subprocess
from typing import TypedDict


class LatencyResult(TypedDict):
    host: str
    resolved_address: str | None
    packets_sent: int
    packets_received: int
    packet_loss_percent: float
    average_latency_ms: float | None
    minimum_latency_ms: float | None
    maximum_latency_ms: float | None
    individual_latencies_ms: list[float]
    error: str | None


def validate_host(host: str) -> str:
    """Validate an IP address or a safe DNS hostname."""
    target = host.strip()
    if not target:
        raise ValueError("Host must not be empty.")

    try:
        ipaddress.ip_address(target)
        return target
    except ValueError:
        pass

    if len(target) > 253:
        raise ValueError("Host name is too long.")

    if target.endswith("."):
        target = target[:-1]

    hostname_pattern = re.compile(
        r"^(?=.{1,253}$)(?!-)[A-Za-z0-9-]{1,63}(?<!-)"
        r"(?:\.(?!-)[A-Za-z0-9-]{1,63}(?<!-))*\.?$"
    )
    if not hostname_pattern.match(target):
        raise ValueError("Host must be a valid IP address or domain name.")

    return target


def measure_latency(
    host: str,
    count: int = 4,
    timeout_ms: int = 1000,
) -> LatencyResult:
    """Run Windows ping and calculate latency statistics from actual replies."""
    target = validate_host(host)
    if count < 1 or count > 10:
        raise ValueError("Count must be between 1 and 10.")
    if timeout_ms < 100 or timeout_ms > 10000:
        raise ValueError("Timeout must be between 100 and 10000 ms.")

    command = [
        "ping.exe",
        "-n",
        str(count),
        "-w",
        str(timeout_ms),
        target,
    ]

    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=(timeout_ms * count / 1000) + 5,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return LatencyResult(
            host=target,
            resolved_address=None,
            packets_sent=count,
            packets_received=0,
            packet_loss_percent=100.0,
            average_latency_ms=None,
            minimum_latency_ms=None,
            maximum_latency_ms=None,
            individual_latencies_ms=[],
            error="Ping process timed out.",
        )
    except OSError as exc:
        return LatencyResult(
            host=target,
            resolved_address=None,
            packets_sent=count,
            packets_received=0,
            packet_loss_percent=100.0,
            average_latency_ms=None,
            minimum_latency_ms=None,
            maximum_latency_ms=None,
            individual_latencies_ms=[],
            error=f"Could not start ping.exe: {exc}",
        )

    output = "\n".join(
        part for part in (completed.stdout, completed.stderr) if part
    )

    reply_pattern = re.compile(
        r"(?:Reply from|来自)\s+([^:\s]+).*?"
        r"(?:time[=<]\s*([0-9]+)|时间[=<]\s*([0-9]+))\s*ms",
        re.IGNORECASE,
    )
    latencies: list[float] = []
    resolved_address: str | None = None

    for line in output.splitlines():
        match = reply_pattern.search(line)
        if not match:
            continue
        resolved_address = resolved_address or match.group(1).strip("[]")
        value = match.group(2) or match.group(3)
        if value:
            latencies.append(float(value))
        else:
            latencies.append(1.0)

    # Preserve replies even if the localized reply format differs.
    if not latencies:
        reply_lines = re.findall(
            r"(?im)^(?:Reply from|来自)\s+[^:\s]+.*$",
            output,
        )
        latencies = []
        received_count = len(reply_lines)
    else:
        received_count = len(latencies)

    packet_loss = (
        ((count - received_count) / count) * 100.0
        if count > 0
        else 100.0
    )
    packet_loss = round(packet_loss, 2)

    error = None
    if received_count == 0:
        error = "Host unreachable or no ICMP replies received."

    return LatencyResult(
        host=target,
        resolved_address=resolved_address,
        packets_sent=count,
        packets_received=received_count,
        packet_loss_percent=packet_loss,
        average_latency_ms=(
            round(sum(latencies) / len(latencies), 2) if latencies else None
        ),
        minimum_latency_ms=min(latencies) if latencies else None,
        maximum_latency_ms=max(latencies) if latencies else None,
        individual_latencies_ms=latencies,
        error=error,
    )
