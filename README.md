# NetMonitor — Network Observability Dashboard

**Design and Development of a Network Observability Dashboard for Real-Time Performance Monitoring**  
*Computer Networks and Network Programming (CNNP) — Project No. 154 · B.Tech CSE · A.Y. 2026–27*

NetMonitor is a centralized, web-based network observability dashboard built with **Python (Flask)**, **MongoDB**, and **Chart.js**. Instead of relying on disconnected, one-off command-line checks, NetMonitor measures, persists, scores, alerts on, and visualizes **latency**, **packet loss**, **throughput**, and **host availability** from a single browser interface.

---

## Repository Layout

| Path | Description |
| --- | --- |
| [`project folder/`](./project%20folder/) | Complete NetMonitor application source code, tests, config, and self-contained README |
| `2520030098_Gutha Sushma Sree/` | Project abstract & member documentation |
| `2520030341_V.G Shanmukhasai/` | Project abstract |
| `2520030563_Siri Manasa/` | Project abstract & member documentation |

---

## Team & Guidance

| Name | Roll Number | Role |
| --- | --- | --- |
| Gutha Sushma Sree | `2520030098` | Team Member |
| V.G Shanmukhasai | `2520030341` | Team Member |
| Siri Manasa | `2520030563` | Team Member |

**Project Guide:** Dr. CH Anuradha, Assistant Professor, Department of Computer Science & Engineering

---

## Problem Statement & Solution

Command-line utilities such as `ping`, `tracert`/`traceroute`, and `iperf3` provide only transient terminal output with no history, visualization, or unified alerting. NetMonitor solves this by:

- Running real network measurements (ICMP ping, TCP loopback socket transfer, or optional `iperf3`) via a Flask REST backend.
- Storing time-series metrics, availability records, health scores, and alerts in **MongoDB** with indexed collections.
- Presenting live charts, a weighted 0–100 network health gauge, device status summaries, historical trends (`15m`, `1h`, `24h`, `7d`), and configurable browser-side alerting in a single responsive dashboard.

---

## Key Features

- **Real-Time Latency Monitoring (`monitoring/latency.py`)**  
  Validates IP addresses and safe DNS hostnames, executes Windows `ping.exe`, parses individual ICMP reply timings, and computes average, minimum, and maximum RTT (ms).
- **Packet Loss Monitoring & Classification (`monitoring/packet_loss.py`)**  
  Calculates packet loss percentage from actual sent/received counts and classifies health using customizable thresholds (defaults: **0–1% Good**, **>1–3% Warning**, **>3% Critical**).
- **On-Demand Throughput Testing (`monitoring/throughput.py`)**  
  Supports a zero-dependency **local TCP loopback socket test** (`local_socket_loopback`) and optional **`iperf3` client mode** against a user-specified server. Tests run on demand so background monitoring does not continuously consume bandwidth.
- **Weighted Network Health Score (`monitoring/network_health.py`)**  
  Computes a transparent **0–100** score with explanatory reasons across four weighted dimensions:
  - **Packet Loss:** 30%
  - **Latency:** 25%
  - **Availability:** 25%
  - **Throughput:** 20%
  - Mapped to status bands: **Excellent** (≥ 90), **Good** (≥ 75), **Moderate** (≥ 50), **Poor** (≥ 25), **Critical** (< 25).
- **Device / Host Management (`routes/hosts.py`)**  
  Full CRUD API to register and remove targets. On startup, the database is pre-seeded with `Google DNS (8.8.8.8)`, `Cloudflare DNS (1.1.1.1)`, `Google (google.com)`, and `Cloudflare (cloudflare.com)`. The UI includes live search and status cycling (`all`, `warning`, `offline`).
- **Persistent MongoDB Storage (`database/db.py`)**  
  Uses 7 indexed collections: `hosts`, `latency_records`, `packet_loss_records`, `throughput_records`, `availability_records`, `alerts`, and `network_health_records`. *(Note: `database/schema.sql` retains the initial SQLite relational schema reference from earlier project design.)*
- **State-Based Alerting with Cooldown (`services/alert_service.py`)**  
  Automatically records alerts in MongoDB with a **10-minute cooldown** to avoid alert spam for:
  - Average latency > 150 ms (`Warning`)
  - Host unreachable / 0 replies (`Critical`)
  - Packet loss > 1% (`Warning`) or > 3% (`Critical`)
  - Throughput < 25 Mbps (`Warning`)
  - Overall network health `Critical` (`Critical`)
  - Optional browser desktop notifications via the Web Notifications API.
- **Interactive Web Dashboard (`templates/index.html`, `static/js/dashboard.js`, `static/css/style.css`)**  
  - Live **Chart.js 4.4.7** line charts for latency, packet loss, and throughput, plus a doughnut gauge for the Network Health score.
  - Historical range selector: `15m`, `1h`, `24h`, and `7d`.
  - **Dark / Light** theme toggle and browser-persisted settings (`localStorage`) for refresh interval (`15s`, `30s`, `60s`) and custom warning/critical thresholds.

---

## Tech Stack

| Layer | Technologies |
| --- | --- |
| Backend | Python 3, Flask `3.1.2` |
| Database | MongoDB with PyMongo `4.15.5` (`network_observability`) |
| Frontend | HTML5, CSS3, Vanilla JavaScript, Chart.js `4.4.7` (CDN) |
| Network Probes | Windows `ping.exe` (ICMP), Python TCP `socket` loopback, optional `iperf3.exe` |
| Testing | `pytest 9.2.0` |

---

## Project Structure (`project folder/`)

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
│   ├── availability.py        # Placeholder module for future host availability extensions
│   ├── latency.py             # Host validation & Windows ping.exe RTT parser
│   ├── network_health.py      # Weighted 0-100 health score calculation
│   ├── packet_loss.py         # Packet-loss calculation & threshold classification
│   ├── throughput.py          # On-demand TCP loopback & optional iperf3 tests
│   └── traceroute.py          # Placeholder module for future traceroute support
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

---

## Quick Start (Windows PowerShell)

### Prerequisites

- **Python 3** (tested on Python 3.14 on Windows 10/11)
- **MongoDB** running locally on `mongodb://127.0.0.1:27017` or a MongoDB Atlas connection URI
- **Optional:** `iperf3.exe` in `PATH` if you want to run `iperf3` throughput tests

### Installation & Run

```powershell
# 1. Navigate into the application directory
cd "project folder"

# 2. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# 4. Start the Flask development server (uses default local MongoDB URI)
python app.py
```

Open **<http://127.0.0.1:5000>** in your browser.

### Connecting to a Custom MongoDB Instance or Atlas

```powershell
cd "project folder"
$env:MONGO_URI = "mongodb+srv://USERNAME:PASSWORD@CLUSTER.mongodb.net/"
$env:MONGO_DATABASE = "network_observability"
python app.py
```

---

## Configuration (Environment Variables)

| Variable | Default | Description |
| --- | --- | --- |
| `FLASK_HOST` | `127.0.0.1` | Interface the Flask server binds to |
| `FLASK_PORT` | `5000` | Port for the Flask server |
| `FLASK_DEBUG` | `1` | Enable Flask debug mode (`1` = on, `0` = off) |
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
| `GET` | `/api/health` | Service health and MongoDB connectivity status (`ok` / `degraded`) |
| `GET` | `/api/dashboard` | Summary of total/active hosts, availability %, and latest metrics |
| `GET` | `/api/hosts` | List all registered monitored hosts |
| `POST` | `/api/hosts` | Register a host (`{"name": "...", "address": "..."}`) |
| `DELETE` | `/api/hosts/<host_id>` | Remove a monitored host by MongoDB ID |
| `GET` | `/api/metrics/latency` | Run ICMP latency check (`?host=<host>&count=4&timeout_ms=1000`) |
| `GET` | `/api/metrics/packet-loss` | Run packet-loss check (`?host=<host>&count=4&timeout_ms=1000&warning_threshold=1&critical_threshold=3`) |
| `POST` | `/api/throughput/test` | Run on-demand throughput test (`local` or `iperf3`) |
| `GET` | `/api/availability` | Fetch the latest 100 host availability records |
| `GET` | `/api/metrics/history` | Fetch time-series data (`?range=15m\|1h\|24h\|7d`) |
| `GET` | `/api/network-health` | Compute and persist the weighted 0–100 network health score |
| `GET` | `/api/alerts` | Fetch the latest 100 recorded alerts |
| `GET` | `/api/reports/status` | Placeholder status endpoint (CSV export planned) |

### Example `curl.exe` Commands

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

---

## Testing

```powershell
cd "project folder"
.venv\Scripts\Activate.ps1
python -m pytest -q
```

> **Note:** Running `pytest` via `python -m pytest -q` ensures the project root is on `sys.path`. All unit tests pass standalone; `test_health_endpoint` expects a reachable MongoDB instance in order to return `"status": "ok"` instead of `"degraded"`.

---

## Platform Notes & Future Scope

- **Windows Utility Dependency:** `monitoring/latency.py` invokes `ping.exe` (`-n`, `-w`) and `monitoring/throughput.py` resolves `iperf3.exe` using `where.exe`. Running on Linux/macOS requires adapting those commands to POSIX `ping` (`-c`, `-W`) and `shutil.which`.
- **Planned Extensions:**
  - **CSV Report Export:** Implement downloadable CSV metric/alert exports in `services/report_service.py` and `routes/reports.py`.
  - **Traceroute Integration:** Implement hop-by-hop path diagnostics in `monitoring/traceroute.py`.
  - **Background Monitoring Worker:** Move periodic polling into `services/monitoring_service.py` so history accumulates even without an open browser tab.
  - **Frontend Modularization:** Split `static/js/dashboard.js` across the reserved `alerts.js`, `charts.js`, and `hosts.js` files.
