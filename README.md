<div align="center">

# NetMonitor — Network Observability Dashboard

**Design and Development of a Network Observability Dashboard for Real-Time Performance Monitoring**

*Computer Networks and Network Programming (CNNP) · Project No. 154 · B.Tech CSE · A.Y. 2026–27*

![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1.2-000000?logo=flask&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-PyMongo_4.15.5-47A248?logo=mongodb&logoColor=white)
![Chart.js](https://img.shields.io/badge/Chart.js-4.4.7-FF6384?logo=chartdotjs&logoColor=white)
![Pytest](https://img.shields.io/badge/pytest-9.2.0-0A9EDC?logo=pytest&logoColor=white)
[![Live Demo](https://img.shields.io/badge/Live_Demo-Vercel-000000?logo=vercel&logoColor=white)](https://cn-project-orpin.vercel.app)

**Live Deployment (Global Access):** [cn-project-orpin.vercel.app](https://cn-project-orpin.vercel.app)

</div>

---

## Table of Contents

- [Overview](#overview)
- [Repository Layout](#repository-layout)
- [System Architecture](#system-architecture)
- [Key Features](#key-features)
- [Health Scoring & Alert Thresholds](#health-scoring--alert-thresholds)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
- [REST API Reference](#rest-api-reference)
- [Project Structure](#project-structure)
- [Testing](#testing)
- [Platform Notes & Roadmap](#platform-notes--roadmap)
- [Team & Guidance](#team--guidance)

---

## Overview

**NetMonitor** is a centralized, web-based network observability dashboard built with **Flask**, **MongoDB**, and **Chart.js**. It measures, persists, scores, alerts on, and visualizes **latency**, **packet loss**, **throughput**, and **host availability** from a single browser interface.

### Why NetMonitor?

| Aspect | Traditional CLI Tools (`ping`, `tracert`, `iperf3`) | NetMonitor Dashboard |
| --- | --- | --- |
| **Visibility** | Disconnected terminal outputs | Unified real-time browser dashboard |
| **History** | Transient; lost when the terminal closes | Persisted in MongoDB (`15m`, `1h`, `24h`, `7d` views) |
| **Health Assessment** | Manual interpretation of raw numbers | Transparent `0–100` weighted health score & status bands |
| **Alerting** | None | Automated cooldown-deduplicated alerts + browser notifications |
| **Multi-Host Tracking** | One command per target | Manage, search, and filter multiple targets in one table |

---

## Repository Layout

| Path | Description |
| --- | --- |
| [`project folder/`](./project%20folder/) | Complete NetMonitor application source code, tests, config, and self-contained README |
| `2520030098_Gutha Sushma Sree/` | Project abstract & member documentation |
| `2520030341_V.G Shanmukhasai/` | Project abstract |
| `2520030563_Siri Manasa/` | Project abstract & member documentation |

---

## System Architecture

```mermaid
flowchart LR
    UI["Web Dashboard (HTML/CSS/JS + Chart.js)"] <-->|"REST JSON / Fetch"| API["Flask REST API (routes/)"]
    API --> Probes["Monitoring Probes (ping.exe, TCP Socket / iperf3, Health Scorer)"]
    API --> Alerts["Alert Engine (10-min cooldown)"]
    API <--> DB[("MongoDB (network_observability · 7 collections)")]
    Alerts --> DB
```

---

## Key Features

| Capability | Module | Description |
| --- | --- | --- |
| **Latency Monitoring** | `monitoring/latency.py` | Validates IP/hostname inputs, runs Windows `ping.exe`, parses individual ICMP reply timings, and reports avg/min/max RTT (ms). |
| **Packet Loss Classification** | `monitoring/packet_loss.py` | Computes packet loss % from actual sent/received counts and classifies hosts as **Good**, **Warning**, or **Critical**. |
| **Throughput Testing** | `monitoring/throughput.py` | On-demand **local TCP loopback** test (zero external traffic) plus optional **`iperf3` client mode** against a configured server. |
| **Network Health Score** | `monitoring/network_health.py` | Weighted `0–100` score across latency, packet loss, throughput, and availability with human-readable status explanations. |
| **Host Management (CRUD)** | `routes/hosts.py` | Register and remove monitored targets; pre-seeded with `8.8.8.8`, `1.1.1.1`, `google.com`, and `cloudflare.com`. |
| **Persistent Storage** | `database/db.py` | Stores metrics across 7 indexed MongoDB collections: `hosts`, `latency_records`, `packet_loss_records`, `throughput_records`, `availability_records`, `alerts`, and `network_health_records`. |
| **State-Based Alerting** | `services/alert_service.py` | Records alerts in MongoDB with a 10-minute cooldown to prevent alert fatigue, with optional Web Notifications API support. |
| **Live Dashboard UI** | `templates/index.html`, `static/js/dashboard.js` | Chart.js live line charts, health doughnut gauge, dark/light theme toggle, search & status filter (`all`/`warning`/`offline`), and `localStorage`-persisted settings (`15s`/`30s`/`60s` refresh). |

---

## Health Scoring & Alert Thresholds

### Weighted Health Score (`0–100`)

| Metric | Weight | Normal / Target Notes |
| --- | --- | --- |
| **Packet Loss** | **30%** | `0%` = full score; degrades linearly up to `20%` loss |
| **Latency** | **25%** | `≤ 50 ms` = full score; degrades linearly up to `300 ms` |
| **Availability** | **25%** | Linear proportion of online monitored hosts (`0–100%`) |
| **Throughput** | **20%** | `≥ 100 Mbps` = full score; scales linearly from `0–100 Mbps` |

**Score Bands:** `90–100` **Excellent** · `75–89` **Good** · `50–74` **Moderate** · `25–49` **Poor** · `0–24` **Critical**

### Automated Alert Rules (10-minute cooldown)

| Alert Type | Trigger Condition | Severity |
| --- | --- | --- |
| **Latency** | Average RTT `> 150 ms` | `Warning` |
| **Availability** | `0` ICMP replies received (host unreachable) | `Critical` |
| **Packet Loss** | Loss `> 1%` (default warning threshold) | `Warning` |
| **Packet Loss** | Loss `> 3%` (default critical threshold) | `Critical` |
| **Throughput** | Upload throughput `< 25 Mbps` | `Warning` |
| **Network Health** | Overall health status is `Critical` (`< 25`) | `Critical` |

---

## Tech Stack

| Layer | Technologies |
| --- | --- |
| **Backend** | Python 3, Flask `3.1.2` |
| **Database** | MongoDB, PyMongo `4.15.5` (`network_observability`) |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript, Chart.js `4.4.7` (CDN) |
| **Network Probes** | Windows `ping.exe` (ICMP), Python TCP `socket` loopback, optional `iperf3.exe` |
| **Testing** | `pytest 9.2.0` |

---

## Getting Started

> [!TIP]
> **Try it globally without local setup:** Open the deployed version at **[cn-project-orpin.vercel.app](https://cn-project-orpin.vercel.app)**.

### Prerequisites

1. **Python 3** (tested on Python 3.14, Windows 10/11)
2. **MongoDB** running locally at `mongodb://127.0.0.1:27017` (or a MongoDB Atlas URI)
3. *(Optional)* **`iperf3.exe`** in `PATH` for `iperf3` throughput tests

### Installation & Run (Windows PowerShell)

```powershell
# 1. Navigate into the application folder
cd "project folder"

# 2. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# 4. Start the Flask development server
python app.py
```

Open **<http://127.0.0.1:5000>** in your browser.

### Connecting to MongoDB Atlas or a Custom Server

```powershell
cd "project folder"
$env:MONGO_URI = "mongodb+srv://USERNAME:PASSWORD@CLUSTER.mongodb.net/"
$env:MONGO_DATABASE = "network_observability"
python app.py
```

### Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `FLASK_HOST` | `127.0.0.1` | Host interface Flask binds to |
| `FLASK_PORT` | `5000` | Server port |
| `FLASK_DEBUG` | `1` | Flask debug mode (`1` = on, `0` = off) |
| `SECRET_KEY` | `development-only-secret` | Flask secret key |
| `MONGO_URI` | `mongodb://127.0.0.1:27017` | MongoDB connection string |
| `MONGO_DATABASE` | `network_observability` | Target MongoDB database name |
| `PACKET_LOSS_WARNING_PERCENT` | `1` | Default packet-loss warning threshold (%) |
| `PACKET_LOSS_CRITICAL_PERCENT` | `3` | Default packet-loss critical threshold (%) |

---

## REST API Reference

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/` | Render the NetMonitor web dashboard UI |
| `GET` | `/api/health` | Service health and MongoDB connectivity (`ok` / `degraded`) |
| `GET` | `/api/dashboard` | Aggregate host counts, availability %, and latest metrics |
| `GET` | `/api/hosts` | List all registered monitored hosts |
| `POST` | `/api/hosts` | Register a host (`{"name": "...", "address": "..."}`) |
| `DELETE` | `/api/hosts/<host_id>` | Remove a monitored host by MongoDB ID |
| `GET` | `/api/metrics/latency` | Run ICMP latency check (`?host=<host>&count=4&timeout_ms=1000`) |
| `GET` | `/api/metrics/packet-loss` | Run packet-loss check (`?host=<host>&count=4&timeout_ms=1000&warning_threshold=1&critical_threshold=3`) |
| `POST` | `/api/throughput/test` | Run on-demand throughput test (`local` or `iperf3`) |
| `GET` | `/api/availability` | Fetch the latest 100 host availability records |
| `GET` | `/api/metrics/history` | Fetch time-series records (`?range=15m\|1h\|24h\|7d`) |
| `GET` | `/api/network-health` | Compute and persist the weighted `0–100` network health score |
| `GET` | `/api/alerts` | Fetch the latest 100 recorded alerts |
| `GET` | `/api/reports/status` | Placeholder status endpoint (CSV export planned) |

<details>
<summary><b>Sample <code>curl.exe</code> commands</b></summary>

```powershell
# Health check
curl.exe http://127.0.0.1:5000/api/health

# Latency test
curl.exe "http://127.0.0.1:5000/api/metrics/latency?host=8.8.8.8&count=4&timeout_ms=1000"

# Packet-loss test
curl.exe "http://127.0.0.1:5000/api/metrics/packet-loss?host=8.8.8.8&count=4&timeout_ms=1000"

# Local TCP loopback throughput test
curl.exe -X POST http://127.0.0.1:5000/api/throughput/test -H "Content-Type: application/json" -d "{\"mode\":\"local\",\"duration_seconds\":1}"

# iPerf3 throughput test (requires iperf3.exe in PATH and a running server)
curl.exe -X POST http://127.0.0.1:5000/api/throughput/test -H "Content-Type: application/json" -d "{\"mode\":\"iperf3\",\"server\":\"127.0.0.1\",\"duration_seconds\":5}"

# Historical metrics & network health
curl.exe "http://127.0.0.1:5000/api/metrics/history?range=1h"
curl.exe http://127.0.0.1:5000/api/network-health
```

</details>

---

## Project Structure

<details>
<summary><b>View full directory tree</b></summary>

```text
project folder/
├── app.py                     # Flask application factory & blueprint registration
├── config.py                  # Environment-based configuration & default thresholds
├── requirements.txt           # Python dependencies (Flask, PyMongo, pytest)
├── README.md                  # Self-contained project documentation
├── database/
│   ├── __init__.py
│   ├── db.py                  # MongoDB connection, indexing, seeding & CRUD helpers
│   └── schema.sql             # Initial relational SQLite schema reference
├── instance/
│   └── .gitkeep               # Local runtime data directory placeholder
├── monitoring/
│   ├── __init__.py
│   ├── availability.py        # Placeholder for future host availability extensions
│   ├── latency.py             # Host validation & Windows ping.exe RTT parser
│   ├── network_health.py      # Weighted 0-100 health score calculation
│   ├── packet_loss.py         # Packet-loss calculation & threshold classification
│   ├── throughput.py          # On-demand TCP loopback & optional iperf3 tests
│   └── traceroute.py          # Placeholder for future traceroute support
├── routes/
│   ├── __init__.py
│   ├── alerts.py              # GET /api/alerts
│   ├── dashboard.py           # GET /, GET /api/health, GET /api/dashboard
│   ├── hosts.py               # GET/POST /api/hosts, DELETE /api/hosts/<host_id>
│   ├── metrics.py             # Latency, packet-loss, throughput, availability, history & health APIs
│   └── reports.py             # GET /api/reports/status (placeholder for CSV export)
├── services/
│   ├── alert_service.py       # Cooldown-deduplicated MongoDB alert creation & resolution
│   ├── monitoring_service.py  # Placeholder for future background monitoring worker
│   └── report_service.py      # Placeholder for future CSV report generation
├── static/
│   ├── assets/.gitkeep
│   ├── css/style.css          # Dark/light dashboard styling
│   └── js/
│       ├── alerts.js          # Reserved modular alert script
│       ├── charts.js          # Reserved modular chart script
│       ├── dashboard.js       # Main dashboard controller, Chart.js & settings logic
│       └── hosts.js           # Reserved modular host script
├── templates/
│   └── index.html             # NetMonitor dashboard page
└── tests/
    ├── test_app.py            # Flask API endpoint tests
    ├── test_latency.py        # Host validation & ping output parsing unit tests
    ├── test_network_health.py # Weighted scoring unit tests
    └── test_packet_loss.py    # Packet-loss calculation & threshold unit tests
```

</details>

---

## Testing

```powershell
cd "project folder"
.venv\Scripts\Activate.ps1
python -m pytest -q
```

> [!NOTE]
> Use `python -m pytest -q` so the project root is included on `sys.path`. All unit tests pass standalone; `test_health_endpoint` requires a reachable MongoDB instance to report `"status": "ok"` instead of `"degraded"`.

---

## Platform Notes & Roadmap

- **Windows Utility Dependency:** `monitoring/latency.py` invokes `ping.exe` (`-n`, `-w`) and `monitoring/throughput.py` resolves `iperf3.exe` via `where.exe`. Linux/macOS support requires adapting those calls to POSIX `ping` (`-c`, `-W`) and `shutil.which`.
- **Database Schema Note:** Persistent storage uses **MongoDB** (`database/db.py`); `database/schema.sql` is retained as the initial SQLite schema reference.
- **Planned Enhancements:**
  - **CSV Report Export** (`services/report_service.py`, `routes/reports.py`)
  - **Traceroute Path Diagnostics** (`monitoring/traceroute.py`)
  - **Background Polling Worker** (`services/monitoring_service.py`)
  - **Frontend Modularization** (`static/js/alerts.js`, `charts.js`, `hosts.js`)

---

## Team & Guidance

| Name | Roll Number | Role |
| --- | --- | --- |
| V G Shanmukhasai | `2520030341` | Team Member |
| G Sushma Sree | `2520030098` | Team Member |
| Siri Manasa | `2520030563` | Team Member |

**Project Guide:** Dr. CH Anuradha, Assistant Professor, Department of Computer Science & Engineering
