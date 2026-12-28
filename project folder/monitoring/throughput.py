"""On-demand throughput measurement using a local socket or iperf3."""

from __future__ import annotations

import json
import socket
import subprocess
import threading
import time
from typing import TypedDict


class ThroughputResult(TypedDict):
    mode: str
    duration_seconds: float
    download_mbps: float | None
    upload_mbps: float | None
    bytes_transferred: int
    server: str
    error: str | None


def get_iperf3_path() -> str | None:
    result = subprocess.run(
        ["where.exe", "iperf3.exe"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode == 0:
        for line in result.stdout.splitlines():
            if line.strip():
                return line.strip()
    return None


def measure_socket_throughput(
    duration_seconds: float = 1.0,
) -> ThroughputResult:
    """Measure loopback socket throughput without external network traffic."""
    if duration_seconds < 0.1 or duration_seconds > 10:
        raise ValueError("Duration must be between 0.1 and 10 seconds.")

    payload = b"n" * 1024
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]
    received = bytearray()
    server_error: list[str] = []

    def receive_loop() -> None:
        try:
            connection, _ = server.accept()
            connection.settimeout(duration_seconds + 2)
            while True:
                data = connection.recv(65536)
                if not data:
                    break
                received.extend(data)
            connection.close()
        except OSError as exc:
            server_error.append(str(exc))
        finally:
            server.close()

    thread = threading.Thread(target=receive_loop, daemon=True)
    thread.start()

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.connect(("127.0.0.1", port))
    client.settimeout(duration_seconds + 2)
    sent_bytes = 0
    start = time.perf_counter()
    deadline = start + duration_seconds

    while time.perf_counter() < deadline:
        try:
            sent_bytes += client.send(payload)
        except (socket.timeout, OSError) as exc:
            server_error.append(str(exc))
            break

    elapsed = max(time.perf_counter() - start, 0.000001)
    client.shutdown(socket.SHUT_WR)
    client.close()
    thread.join(timeout=2)

    # The loopback transfer represents the same payload in each direction
    # only after the server has acknowledged receipt through the socket.
    upload_mbps = round((sent_bytes * 8) / elapsed / 1_000_000, 2)
    download_mbps = round((len(received) * 8) / elapsed / 1_000_000, 2)

    return ThroughputResult(
        mode="local_socket_loopback",
        duration_seconds=round(elapsed, 4),
        download_mbps=download_mbps,
        upload_mbps=upload_mbps,
        bytes_transferred=max(sent_bytes, len(received)),
        server="127.0.0.1",
        error="; ".join(server_error) if server_error else None,
    )


def measure_iperf3_throughput(
    server: str,
    duration_seconds: float = 5,
) -> ThroughputResult:
    """Run an iperf3 client against an explicitly configured server."""
    iperf3 = get_iperf3_path()
    if not iperf3:
        raise RuntimeError("iperf3.exe was not found in PATH.")
    if not server or any(char.isspace() for char in server):
        raise ValueError("A valid iperf3 server address is required.")
    if duration_seconds < 1 or duration_seconds > 30:
        raise ValueError("Duration must be between 1 and 30 seconds.")

    try:
        completed = subprocess.run(
            [
                iperf3,
                "-c",
                server,
                "-t",
                str(int(duration_seconds)),
                "-J",
            ],
            capture_output=True,
            text=True,
            timeout=duration_seconds + 15,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("iperf3 test timed out.")
    except OSError as exc:
        raise RuntimeError(f"Could not start iperf3: {exc}") from exc

    if completed.returncode != 0:
        message = completed.stderr.strip() or completed.stdout.strip()
        raise RuntimeError(message or "iperf3 test failed.")

    try:
        report = json.loads(completed.stdout)
        sent = report["end"]["sum_sent"]
        received = report["end"]["sum_received"]
        return ThroughputResult(
            mode="iperf3",
            duration_seconds=round(float(sent["seconds"]), 4),
            download_mbps=round(
                float(received["bits_per_second"]) / 1_000_000,
                2,
            ),
            upload_mbps=round(
                float(sent["bits_per_second"]) / 1_000_000,
                2,
            ),
            bytes_transferred=int(sent["bytes"]),
            server=server,
            error=None,
        )
    except (KeyError, ValueError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Could not parse iperf3 output: {exc}") from exc
