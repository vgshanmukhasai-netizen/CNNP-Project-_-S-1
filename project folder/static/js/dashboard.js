let monitoredHosts = [];
let currentMeasurements = [];
let deviceFilter = "all";
let seenAlertIds = new Set();
let refreshInProgress = false;
let refreshTimer = null;
let monitorSettings = {
    refreshSeconds: 30,
    latencyWarningMs: 150,
    lossWarningPercent: 1,
    lossCriticalPercent: 3,
    theme: "dark",
};

const lineChart = (id, label, color, units = "") => new Chart(
    document.getElementById(id),
    {
        type: "line",
        data: {
            labels: [],
            datasets: [{
                label,
                data: [],
                borderColor: color,
                backgroundColor: `${color}22`,
                fill: true,
                tension: 0.35,
                pointRadius: 2,
                borderWidth: 2,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 250 },
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { color: "rgba(140,155,175,.08)" }, ticks: { color: "#8996aa", maxTicksLimit: 7 } },
                y: { beginAtZero: true, grid: { color: "rgba(140,155,175,.08)" }, ticks: { color: "#8996aa", callback: value => `${value}${units}` } },
            },
        },
    },
);

const latencyChart = lineChart("latency-chart", "Latency", "#3b82f6", " ms");
const packetLossChart = lineChart("packet-loss-chart", "Packet loss", "#f2ba27", "%");
const throughputChart = lineChart("throughput-chart", "Throughput", "#20c7dd", " Mbps");
const healthChart = new Chart(document.getElementById("health-chart"), {
    type: "doughnut",
    data: {
        labels: ["Health score", "Remaining"],
        datasets: [{
            data: [0, 100],
            backgroundColor: ["#10c878", "#253044"],
            borderWidth: 0,
            hoverOffset: 0,
            borderRadius: 8,
        }],
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "78%",
        rotation: 225,
        circumference: 270,
        plugins: { legend: { display: false }, tooltip: { enabled: false } },
    },
});

function setTheme(theme) {
    document.body.classList.toggle("light", theme === "light");
    localStorage.setItem("network-dashboard-theme", theme);
    monitorSettings.theme = theme;
    localStorage.setItem("network-monitor-settings", JSON.stringify(monitorSettings));
}

try {
    const savedSettings = JSON.parse(localStorage.getItem("network-monitor-settings") || "{}");
    monitorSettings = { ...monitorSettings, ...savedSettings };
} catch (error) {
    console.warn("Saved dashboard settings could not be read; using defaults.", error);
}
monitorSettings.theme = localStorage.getItem("network-dashboard-theme") || monitorSettings.theme;
setTheme(monitorSettings.theme);
document.getElementById("setting-refresh").value = String(monitorSettings.refreshSeconds);
document.getElementById("setting-theme").value = monitorSettings.theme;
document.getElementById("setting-latency").value = String(monitorSettings.latencyWarningMs);
document.getElementById("setting-loss-warning").value = String(monitorSettings.lossWarningPercent);
document.getElementById("setting-loss-critical").value = String(monitorSettings.lossCriticalPercent);
document.getElementById("theme-toggle").addEventListener("click", () => {
    setTheme(document.body.classList.contains("light") ? "dark" : "light");
});

function escapeHtml(value) {
    const node = document.createElement("span");
    node.textContent = value ?? "";
    return node.innerHTML;
}

function setStatus(message, connected = true) {
    const status = document.getElementById("refresh-status");
    status.lastChild.textContent = message;
    status.classList.toggle("disconnected", !connected);
}

async function loadHosts() {
    const response = await fetch("/api/hosts");
    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || "Could not load monitored devices.");
    }

    monitoredHosts = await response.json();
    const selector = document.getElementById("latency-host");
    const previousAddress = selector.value;
    selector.innerHTML = monitoredHosts.map(host =>
        `<option value="${escapeHtml(host.address)}">${escapeHtml(host.name)}</option>`
    ).join("");
    if (monitoredHosts.some(host => host.address === previousAddress)) {
        selector.value = previousAddress;
    }
}

async function measureDevice(host) {
    const query = new URLSearchParams({
        host: host.address,
        count: "4",
        timeout_ms: "1000",
        warning_threshold: String(monitorSettings.lossWarningPercent),
        critical_threshold: String(monitorSettings.lossCriticalPercent),
    });
    const [latencyResponse, lossResponse] = await Promise.all([
        fetch(`/api/metrics/latency?${query}`),
        fetch(`/api/metrics/packet-loss?${query}`),
    ]);
    const latency = await latencyResponse.json();
    const packetLoss = await lossResponse.json();
    if (!latencyResponse.ok) throw new Error(latency.error || "Latency request failed.");
    if (!lossResponse.ok) throw new Error(packetLoss.error || "Packet-loss request failed.");
    return { host, latency, packetLoss };
}

function deviceState(item) {
    if (!item || item.latency.packets_received === 0) return "offline";
    if (
        item.packetLoss.packet_loss_percent > monitorSettings.lossWarningPercent ||
        (item.latency.average_latency_ms ?? 0) > monitorSettings.latencyWarningMs
    ) {
        return "warning";
    }
    return "online";
}

function renderDevices() {
    const table = document.getElementById("host-table-body");
    const search = document.getElementById("device-search").value.trim().toLowerCase();
    const globalSearch = document.getElementById("global-search").value.trim().toLowerCase();
    const terms = `${search} ${globalSearch}`.trim();
    const rows = currentMeasurements.filter(item => {
        const state = deviceState(item);
        const matchesFilter = deviceFilter === "all" || state === deviceFilter;
        const matchesSearch = !terms ||
            `${item.host.name} ${item.host.address} ${item.latency.resolved_address || ""}`.toLowerCase().includes(terms);
        return matchesFilter && matchesSearch;
    });

    if (!currentMeasurements.length) {
        table.innerHTML = '<tr><td colspan="7" class="empty-cell">No registered devices.</td></tr>';
        return;
    }
    if (!rows.length) {
        table.innerHTML = '<tr><td colspan="7" class="empty-cell">No devices match this search or filter.</td></tr>';
        document.getElementById("device-count-label").textContent = "Showing 0 devices";
        return;
    }
    document.getElementById("device-count-label").textContent =
        `Showing ${rows.length} of ${currentMeasurements.length} devices`;

    const now = new Date();
    table.innerHTML = rows.map(item => {
        const state = deviceState(item);
        const loss = item.packetLoss.packet_loss_percent;
        const response = item.latency.average_latency_ms;
        const address = item.latency.resolved_address || item.host.address;
        const type = item.host.address.match(/^\d{1,3}(\.\d{1,3}){3}$/) ? "IP Host" : "Domain";
        const iconClass = state === "offline" ? "offline" : type === "Domain" ? "domain" : "";
        const lossStyle = loss > 3 ? "critical" : loss > 1 ? "warning" : "";
        return `<tr data-state="${state}">
            <td><span class="device-name"><i class="device-avatar ${iconClass}">${type === "Domain" ? "⌘" : "▤"}</i>${escapeHtml(item.host.name)}</span></td>
            <td>${type}</td>
            <td>${escapeHtml(address)}</td>
            <td><span class="status-pill ${state}">${state}</span></td>
            <td class="response-value">${response === null ? "—" : `${response.toFixed(1)} ms`}</td>
            <td><span class="loss-value"><span class="loss-bar ${lossStyle}"><i style="width:${Math.min(100, Math.max(loss, 3))}%"></i></span>${loss.toFixed(1)}%</span></td>
            <td><button class="row-action" type="button" data-host-id="${escapeHtml(item.host.id)}" aria-label="Remove ${escapeHtml(item.host.name)}">⋮</button></td>
        </tr>`;
    }).join("");
}

function updateSummary() {
    let online = 0;
    let warning = 0;
    let offline = 0;
    currentMeasurements.forEach(item => {
        const state = deviceState(item);
        if (state === "online") online++;
        if (state === "warning") warning++;
        if (state === "offline") offline++;
    });
    document.getElementById("total-devices").textContent = currentMeasurements.length;
    document.getElementById("online-devices").textContent = online;
    document.getElementById("warning-devices").textContent = warning;
    document.getElementById("offline-devices").textContent = offline;
    document.getElementById("total-hosts-value").textContent = monitoredHosts.length;
    const available = currentMeasurements.length
        ? (online / currentMeasurements.length) * 100
        : 0;
    document.getElementById("availability-value").textContent = `${available.toFixed(0)}%`;
    document.getElementById("availability-detail").textContent = `${online} of ${currentMeasurements.length} responding`;
}

function appendChartPoint(chart, label, value, maxPoints = 40) {
    chart.data.labels.push(label);
    chart.data.datasets[0].data.push(value);
    if (chart.data.labels.length > maxPoints) {
        chart.data.labels.shift();
        chart.data.datasets[0].data.shift();
    }
    chart.update();
}

async function loadHistory() {
    const range = document.getElementById("history-range").value;
    const response = await fetch(`/api/metrics/history?range=${encodeURIComponent(range)}`);
    if (!response.ok) return;
    const history = await response.json();
    packetLossChart.data.labels = history.packet_loss.map(item => new Date(item.measured_at).toLocaleTimeString());
    packetLossChart.data.datasets[0].data = history.packet_loss.map(item => item.packet_loss_percent);
    packetLossChart.update();
    throughputChart.data.labels = history.throughput.map(item => new Date(item.measured_at).toLocaleTimeString());
    throughputChart.data.datasets[0].data = history.throughput.map(item => item.upload_mbps);
    throughputChart.update();
}

async function loadAlerts() {
    const response = await fetch("/api/alerts");
    if (!response.ok) return;
    const alerts = await response.json();
    const activeAlerts = alerts.filter(alert => alert.resolved === false).slice(0, 6);
    document.getElementById("alert-count").textContent = activeAlerts.length;
    const list = document.getElementById("alert-list");
    if (!activeAlerts.length) {
        list.innerHTML = '<p class="empty-state">No active alerts. Conditions are currently within monitored thresholds.</p>';
        return;
    }
    list.innerHTML = activeAlerts.map(alert =>
        `<div class="alert-item ${alert.severity === "Critical" ? "critical" : ""}"><strong>${escapeHtml(alert.alert_type)}</strong> — ${escapeHtml(alert.description)} <small>${escapeHtml(alert.created_at)}</small></div>`
    ).join("");

    if ("Notification" in window && Notification.permission === "granted") {
        activeAlerts.forEach(alert => {
            if (!seenAlertIds.has(alert._id)) {
                seenAlertIds.add(alert._id);
                new Notification(alert.alert_type || "Network alert", { body: alert.description });
            }
        });
    }
}

async function refreshDashboard() {
    if (refreshInProgress) return;
    refreshInProgress = true;
    setStatus("Updating");
    try {
        await loadHosts();
        const results = await Promise.all(monitoredHosts.map(async host => {
            try {
                return await measureDevice(host);
            } catch (error) {
                return {
                    host,
                    latency: { packets_sent: 4, packets_received: 0, average_latency_ms: null, resolved_address: null },
                    packetLoss: { packet_loss_percent: 100, status: "Critical" },
                    measurementError: error.message,
                };
            }
        }));
        currentMeasurements = results;
        const selectedAddress = document.getElementById("latency-host").value;
        const selected = results.find(item => item.host.address === selectedAddress) || results[0];
        const now = new Date();
        const label = now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
        if (selected) {
            const latency = selected.latency.average_latency_ms;
            const loss = selected.packetLoss.packet_loss_percent;
            document.getElementById("latency-value").textContent = latency === null ? "— ms" : `${latency.toFixed(1)} ms`;
            document.getElementById("latency-detail").textContent = latency === null ? "No ICMP response" : `Min ${selected.latency.minimum_latency_ms} / Max ${selected.latency.maximum_latency_ms}`;
            document.getElementById("packet-loss-value").textContent = `${loss.toFixed(1)}%`;
            document.getElementById("packet-status").textContent = selected.packetLoss.status;
            appendChartPoint(latencyChart, label, latency);
        }
        renderDevices();
        updateSummary();

        const healthResponse = await fetch("/api/network-health");
        if (healthResponse.ok) {
            const health = await healthResponse.json();
            document.getElementById("health-score-value").textContent = health.score.toFixed(0);
            document.getElementById("health-status").textContent = health.status;
            const scoreColor = health.score >= 75
                ? "#10c878"
                : health.score >= 50
                    ? "#f2ba27"
                    : "#ef5965";
            healthChart.data.datasets[0].data = [
                health.score,
                Math.max(0, 100 - health.score),
            ];
            healthChart.data.datasets[0].backgroundColor = [
                scoreColor,
                document.body.classList.contains("light") ? "#e1e7ef" : "#253044",
            ];
            healthChart.update();
        }
        await Promise.all([loadHistory(), loadAlerts()]);
        setStatus(`Updated ${now.toLocaleTimeString()}`);
    } catch (error) {
        setStatus(error.message || "Update failed", false);
        document.getElementById("alert-list").innerHTML =
            `<p class="empty-state">${escapeHtml(error.message)}</p>`;
    } finally {
        refreshInProgress = false;
    }
}

document.getElementById("show-add-host").addEventListener("click", () => {
    const form = document.getElementById("host-form");
    form.hidden = !form.hidden;
    if (!form.hidden) document.getElementById("host-name").focus();
});
document.getElementById("cancel-add-host").addEventListener("click", () => {
    document.getElementById("host-form").hidden = true;
});
document.getElementById("host-form").addEventListener("submit", async event => {
    event.preventDefault();
    const response = await fetch("/api/hosts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            name: document.getElementById("host-name").value.trim(),
            address: document.getElementById("host-address").value.trim(),
        }),
    });
    const result = await response.json();
    if (!response.ok) {
        setStatus(result.error || "Could not add device", false);
        return;
    }
    event.target.reset();
    event.target.hidden = true;
    await refreshDashboard();
});
document.getElementById("host-table-body").addEventListener("click", async event => {
    const button = event.target.closest(".row-action");
    if (!button) return;
    const host = monitoredHosts.find(item => item.id === button.dataset.hostId);
    if (!host || !window.confirm(`Remove ${host.name} from monitoring?`)) return;
    const response = await fetch(`/api/hosts/${encodeURIComponent(button.dataset.hostId)}`, { method: "DELETE" });
    if (!response.ok) {
        setStatus("Could not remove device", false);
        return;
    }
    await refreshDashboard();
});
document.getElementById("device-search").addEventListener("input", renderDevices);
document.getElementById("global-search").addEventListener("input", renderDevices);
document.getElementById("filter-devices").addEventListener("click", event => {
    const sequence = ["all", "warning", "offline"];
    deviceFilter = sequence[(sequence.indexOf(deviceFilter) + 1) % sequence.length];
    event.currentTarget.title = `Filter: ${deviceFilter}`;
    renderDevices();
});
document.getElementById("latency-host").addEventListener("change", refreshDashboard);
document.getElementById("history-range").addEventListener("change", loadHistory);

document.getElementById("settings-form").addEventListener("submit", async event => {
    event.preventDefault();
    const refreshSeconds = Number(document.getElementById("setting-refresh").value);
    const latencyWarningMs = Number(document.getElementById("setting-latency").value);
    const lossWarningPercent = Number(document.getElementById("setting-loss-warning").value);
    const lossCriticalPercent = Number(document.getElementById("setting-loss-critical").value);
    const theme = document.getElementById("setting-theme").value;

    if (![15, 30, 60].includes(refreshSeconds)) {
        return showSettingsError("Choose a supported refresh interval.");
    }
    if (!Number.isFinite(latencyWarningMs) || latencyWarningMs < 1 || latencyWarningMs > 5000) {
        return showSettingsError("Latency threshold must be between 1 and 5000 ms.");
    }
    if (
        !Number.isFinite(lossWarningPercent) ||
        !Number.isFinite(lossCriticalPercent) ||
        lossWarningPercent < 0 ||
        lossCriticalPercent > 100 ||
        lossWarningPercent > lossCriticalPercent
    ) {
        return showSettingsError("Packet-loss thresholds must be between 0 and 100%, with critical at least warning.");
    }

    monitorSettings = {
        refreshSeconds,
        latencyWarningMs,
        lossWarningPercent,
        lossCriticalPercent,
        theme: theme === "light" ? "light" : "dark",
    };
    localStorage.setItem("network-monitor-settings", JSON.stringify(monitorSettings));
    setTheme(monitorSettings.theme);
    startRefreshTimer();
    document.getElementById("settings-save-status").textContent = "Settings saved and applied.";
    await refreshDashboard();
});

function showSettingsError(message) {
    const status = document.getElementById("settings-save-status");
    status.textContent = message;
    status.classList.add("settings-error");
}

document.getElementById("settings-form").addEventListener("input", () => {
    const status = document.getElementById("settings-save-status");
    status.textContent = "";
    status.classList.remove("settings-error");
});

document.getElementById("reset-settings").addEventListener("click", () => {
    monitorSettings = {
        refreshSeconds: 30,
        latencyWarningMs: 150,
        lossWarningPercent: 1,
        lossCriticalPercent: 3,
        theme: "dark",
    };
    document.getElementById("setting-refresh").value = "30";
    document.getElementById("setting-latency").value = "150";
    document.getElementById("setting-loss-warning").value = "1";
    document.getElementById("setting-loss-critical").value = "3";
    document.getElementById("setting-theme").value = "dark";
    localStorage.setItem("network-monitor-settings", JSON.stringify(monitorSettings));
    setTheme("dark");
    startRefreshTimer();
    document.getElementById("settings-save-status").textContent = "Defaults restored.";
});

function startRefreshTimer() {
    if (refreshTimer !== null) {
        window.clearInterval(refreshTimer);
    }
    refreshTimer = window.setInterval(
        refreshDashboard,
        monitorSettings.refreshSeconds * 1000,
    );
}
document.getElementById("request-notifications").addEventListener("click", async () => {
    if (!("Notification" in window)) {
        setStatus("Browser notifications are unsupported", false);
        return;
    }
    const permission = await Notification.requestPermission();
    if (permission !== "granted") setStatus("Notification permission was not granted", false);
});
document.getElementById("throughput-test").addEventListener("click", async event => {
    const button = event.currentTarget;
    button.disabled = true;
    button.textContent = "Testing...";
    try {
        const response = await fetch("/api/throughput/test", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ mode: "local", duration_seconds: 1 }),
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Throughput test failed");
        document.getElementById("throughput-value").textContent = `${result.upload_mbps.toFixed(2)} Mbps`;
        document.getElementById("throughput-detail").textContent = `${result.mode} · ${result.duration_seconds.toFixed(2)} s`;
        await loadHistory();
    } catch (error) {
        document.getElementById("throughput-detail").textContent = error.message;
    } finally {
        button.disabled = false;
        button.textContent = "Run Test";
    }
});

refreshDashboard();
startRefreshTimer();
