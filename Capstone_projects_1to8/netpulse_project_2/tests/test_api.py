import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes.devices import get_device_service
from app.services.device_service import DeviceService


@pytest.fixture
def client():
    service = DeviceService(InMemoryDeviceRepository())
    app.dependency_overrides[get_device_service] = lambda: service
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def device():
    return {
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
        "status": "online",
    }


def test_endpoints_and_transition(client, device):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.post("/devices", json=device).status_code == 201
    assert client.post("/devices", json=device).status_code == 409
    assert len(client.get("/devices").json()) == 1
    assert client.get("/devices/RTR-101").json() == device
    for _ in range(2):
        response = client.patch("/devices/RTR-101/status", json={"status": "offline"})
        assert response.status_code == 200
        assert response.json()["status"] == "offline"
    alerts = client.get("/alerts").json()
    assert len(alerts) == 1
    assert alerts[0]["device_id"] == "RTR-101"
    summary = client.get("/devices/summary").json()
    assert summary == {
        "total_devices": 1,
        "online_count": 0,
        "offline_count": 1,
        "device_types": ["router"],
    }
    probe = client.get("/devices/RTR-101/probe")
    assert probe.status_code == 200
    assert probe.json() == {"device_id": "RTR-101", "reachable": True, "simulated": True}
    assert client.get("/devices/RTR-101").json()["status"] == "offline"
    assert len(client.get("/alerts").json()) == 1
    assert client.get("/devices/missing").status_code == 404
    assert client.patch("/devices/missing/status", json={"status": "offline"}).status_code == 404
    assert client.get("/devices/missing/probe").status_code == 404


@pytest.mark.parametrize(
    ("field", "value"),
    [("ip_address", "2001:db8::1"), ("ip_address", "not-an-ip"),
     ("device_type", "firewall"), ("status", "unknown")],
)
def test_invalid_device_fields_return_422(client, device, field, value):
    device[field] = value
    assert client.post("/devices", json=device).status_code == 422


def test_openapi_contract(client):
    schema = client.get("/openapi.json").json()
    assert set(schema["paths"]) == {
        "/devices",
        "/devices/summary",
        "/devices/{device_id}",
        "/devices/{device_id}/status",
        "/devices/{device_id}/probe",
        "/alerts",
        "/health",
    }
    assert "409" in schema["paths"]["/devices"]["post"]["responses"]
    assert "404" in schema["paths"]["/devices/{device_id}"]["get"]["responses"]
    assert "404" in schema["paths"]["/devices/{device_id}/status"]["patch"]["responses"]
    assert client.get("/docs").status_code == 200
    assert client.get("/swagger-ui/swagger-ui-bundle.js").status_code == 200
    assert client.get("/swagger-ui/swagger-ui.css").status_code == 200