PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS hosts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    address TEXT NOT NULL UNIQUE,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    last_status TEXT,
    last_success_at TEXT,
    last_failure_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS latency_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    host_id INTEGER NOT NULL,
    packets_sent INTEGER NOT NULL CHECK (packets_sent >= 0),
    packets_received INTEGER NOT NULL CHECK (packets_received >= 0),
    average_latency_ms REAL,
    minimum_latency_ms REAL,
    maximum_latency_ms REAL,
    measured_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (host_id) REFERENCES hosts(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS packet_loss_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    host_id INTEGER NOT NULL,
    packets_sent INTEGER NOT NULL CHECK (packets_sent >= 0),
    packets_received INTEGER NOT NULL CHECK (packets_received >= 0),
    packet_loss_percent REAL NOT NULL CHECK (
        packet_loss_percent >= 0 AND packet_loss_percent <= 100
    ),
    status TEXT NOT NULL,
    measured_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (host_id) REFERENCES hosts(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS throughput_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    host_id INTEGER,
    mode TEXT NOT NULL,
    download_mbps REAL,
    upload_mbps REAL,
    duration_seconds REAL,
    bytes_transferred INTEGER NOT NULL DEFAULT 0,
    measured_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (host_id) REFERENCES hosts(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS availability_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    host_id INTEGER NOT NULL,
    status TEXT NOT NULL,
    resolved_address TEXT,
    checked_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (host_id) REFERENCES hosts(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    host_id INTEGER,
    alert_type TEXT NOT NOT NULL,
    severity TEXT NOT NULL,
    description TEXT NOT NULL,
    metric_value REAL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (host_id) REFERENCES hosts(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS network_health_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    host_id INTEGER,
    score REAL NOT NULL CHECK (score >= 0 AND score <= 100),
    status TEXT NOT NULL,
    measured_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (host_id) REFERENCES hosts(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_latency_host_time
    ON latency_records(host_id, measured_at);
CREATE INDEX IF NOT EXISTS idx_packet_loss_host_time
    ON packet_loss_records(host_id, measured_at);
CREATE INDEX IF NOT EXISTS idx_throughput_time
    ON throughput_records(measured_at);
CREATE INDEX IF NOT EXISTS idx_availability_host_time
    ON availability_records(host_id, checked_at);
CREATE INDEX IF NOT EXISTS idx_alerts_created
    ON alerts(created_at);
CREATE INDEX IF NOT EXISTS idx_health_time
    ON network_health_records(measured_at);
