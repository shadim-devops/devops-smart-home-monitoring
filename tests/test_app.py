from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] in ["healthy", "ok"]


def test_metrics_endpoint():
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "text/plain" in response.headers["content-type"]
    assert b"app_requests_total" in response.content or b"python_info" in response.content


def test_unknown_device():
    assert client.post('/toggle/unknown').status_code == 404


def test_dashboard_and_devices():
    assert client.get('/').status_code == 200
    assert len(client.get('/devices').json()['devices']) == 4


def test_toggle_plug():
    before = client.get('/plugs').json()['plug_1']['power_on']
    try:
        response = client.post('/toggle/plug_1')
        assert response.status_code == 200
        assert response.json()['data']['power_on'] != before
    finally:
        client.post('/toggle/plug_1')
