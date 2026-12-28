from app import create_app


def test_health_endpoint():
    app = create_app()
    app.config.update(TESTING=True)

    client = app.test_client()
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_home_page():
    app = create_app()
    app.config.update(TESTING=True)

    response = app.test_client().get("/")

    assert response.status_code == 200
    assert b"NetMonitor" in response.data


def test_latency_requires_host():
    app = create_app()
    app.config.update(TESTING=True)

    response = app.test_client().get("/api/metrics/latency")

    assert response.status_code == 400
    assert "host" in response.get_json()["error"].lower()


def test_packet_loss_requires_host():
    app = create_app()
    app.config.update(TESTING=True)

    response = app.test_client().get("/api/metrics/packet-loss")

    assert response.status_code == 400
    assert "host" in response.get_json()["error"].lower()


def test_throughput_local_test():
    app = create_app()
    app.config.update(TESTING=True)

    response = app.test_client().post(
        "/api/throughput/test",
        json={"mode": "local", "duration_seconds": 0.2},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["mode"] == "local_socket_loopback"
    assert payload["upload_mbps"] is not None


def test_dashboard_endpoint():
    app = create_app()
    app.config.update(TESTING=True)

    response = app.test_client().get("/api/dashboard")

    assert response.status_code in (200, 503)
    if response.status_code == 200:
        payload = response.get_json()
        assert "total_hosts" in payload
        assert "availability_percent" in payload


def test_hosts_endpoint():
    app = create_app()
    app.config.update(TESTING=True)

    response = app.test_client().get("/api/hosts")

    assert response.status_code in (200, 503)


def test_network_health_endpoint():
    app = create_app()
    app.config.update(TESTING=True)

    response = app.test_client().get("/api/network-health")

    assert response.status_code in (200, 503)
    if response.status_code == 200:
        payload = response.get_json()
        assert 0 <= payload["score"] <= 100
        assert payload["status"] in (
            "Excellent",
            "Good",
            "Moderate",
            "Poor",
            "Critical",
        )


def test_alerts_endpoint():
    app = create_app()
    app.config.update(TESTING=True)

    response = app.test_client().get("/api/alerts")

    assert response.status_code in (200, 503)
