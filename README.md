<div align="center">

# NetMonitor — Network Observability Dashboard

**Design and Development of a Network Observability Dashboard for Real-Time Performance Monitoring**

*CNNP Project No. 154 · B.Tech CSE · A.Y. 2026–27*

![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1.2-000000?logo=flask&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-PyMongo_4.15.5-47A248?logo=mongodb&logoColor=white)
![Chart.js](https://img.shields.io/badge/Chart.js-4.4.7-FF6384?logo=chartdotjs&logoColor=white)
[![Live Demo](https://img.shields.io/badge/Live_Demo-Vercel-000000?logo=vercel&logoColor=white)](https://cn-project-orpin.vercel.app)

**Live Deployment (Global Access):** [cn-project-orpin.vercel.app](https://cn-project-orpin.vercel.app)

</div>

---

## Overview

**NetMonitor** is a centralized web dashboard that replaces disconnected command-line checks with real-time **latency**, **packet loss**, **throughput**, and **host availability** monitoring. It persists historical records in MongoDB, calculates a weighted `0–100` network health score, triggers cooldown-deduplicated alerts, and visualizes live trends with Chart.js.

---

## Repository Layout

| Path | Description |
| --- | --- |
| [`project folder/`](./project%20folder/) | NetMonitor application source code, tests, and config |
| `2520030098_Gutha Sushma Sree/` | Project abstract & member documentation |
| `2520030341_V.G Shanmukhasai/` | Project abstract |
| `2520030563_Siri Manasa/` | Project abstract & member documentation |

---

## Project Workflow

```mermaid
flowchart TD
    A["User Opens Dashboard (Live Vercel / Local)"] --> B["Manage & Select Target Hosts (IP / Domain)"]
    B --> C["Flask REST API (routes/)"]
    C --> P1["ICMP Latency Probe (ping.exe · Avg/Min/Max ms)"]
    C --> P2["Packet Loss Probe (Good / Warning / Critical)"]
    C --> P3["On-Demand Throughput (TCP Loopback / iperf3)"]
    P1 --> D[("Persist Metrics in MongoDB (network_observability)")]
    P2 --> D
    P3 --> D
    D --> E["Compute Health Score (0–100)"]
    D --> F["Evaluate Alert Rules (10-min Cooldown)"]
    E --> G["Update Live Chart.js Graphs, Health Gauge & Alerts"]
    F --> G
    G -->|"Auto-refresh (15s / 30s / 60s)"| B
```

---

## Key Features

- **Latency Monitoring:** Validates IPs/domains and parses ICMP RTT (avg/min/max ms) via Windows `ping.exe`.
- **Packet Loss Classification:** Tracks sent/received counts and flags loss as **Good** (`≤1%`), **Warning** (`>1–3%`), or **Critical** (`>3%`).
- **On-Demand Throughput:** Measures transfer speed via a local TCP loopback socket test or optional `iperf3` server mode.
- **Weighted Health Score (`0–100`):** Combines Packet Loss (30%), Latency (25%), Availability (25%), and Throughput (20%) into a single status gauge.
- **MongoDB Persistence & Alerts:** Stores time-series data in 7 indexed collections and deduplicates alerts with a 10-minute cooldown.
- **Interactive Dashboard:** Chart.js live graphs, historical views (`15m`, `1h`, `24h`, `7d`), search/filter controls, dark/light theme, and browser-saved settings.

---

## Tech Stack

| Layer | Technologies |
| --- | --- |
| **Backend** | Python 3, Flask `3.1.2` |
| **Database** | MongoDB, PyMongo `4.15.5` |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript, Chart.js `4.4.7` |
| **Probes & Testing** | Windows `ping.exe`, TCP `socket` loopback, optional `iperf3`, `pytest 9.2.0` |

---

## Core API Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service and MongoDB status |
| `GET` | `/api/dashboard` | Host counts, availability %, and latest metrics |
| `GET/POST/DELETE` | `/api/hosts` | Manage monitored targets (`/<host_id>` for delete) |
| `GET` | `/api/metrics/latency` | Run ICMP latency check (`?host=...`) |
| `GET` | `/api/metrics/packet-loss` | Run packet-loss check (`?host=...`) |
| `POST` | `/api/throughput/test` | Run throughput test (`local` or `iperf3`) |
| `GET` | `/api/metrics/history` | Time-series data (`?range=15m\|1h\|24h\|7d`) |
| `GET` | `/api/network-health` | Compute and store `0–100` health score |
| `GET` | `/api/alerts` | Fetch latest 100 recorded alerts |

---

## Quick Start

> [!TIP]
> **Global access (no setup):** Open **[cn-project-orpin.vercel.app](https://cn-project-orpin.vercel.app)**.

To run locally with Python 3 and MongoDB (`mongodb://127.0.0.1:27017` by default):

```powershell
cd "project folder"
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Open **<http://127.0.0.1:5000>**. To run tests: `python -m pytest -q`.

---

## Team & Guidance

| Name | Roll Number | Role |
| --- | --- | --- |
| V G Shanmukhasai | `2520030341` | Team Member |
| G Sushma Sree | `2520030098` | Team Member |
| Siri Manasa | `2520030563` | Team Member |

**Project Guide:** Dr. CH Anuradha, Assistant Professor, CSE
