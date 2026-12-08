import asyncio
from datetime import timezone

import pytest

from app.models import DeviceCreate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)
from app.services.probe import simulate_device_probe


@pytest.fixture
def service() -> DeviceService:
    return DeviceService(InMemoryDeviceRepository())


def make_device(
    status: str = "online", device_id: str = "RTR-101", device_type: str = "router"
) -> DeviceCreate:
    return DeviceCreate(
        device_id=device_id,
        name="Branch Router",
        device_type=device_type,
        ip_address="192.168.10.1",
        status=status,
    )


def test_registration_and_lookup(service: DeviceService) -> None:
    device = service.register(make_device())
    assert device.status == "online"
    assert service.get(device.device_id) == device
    assert service.list() == [device]


def test_duplicate_registration(service: DeviceService) -> None:
    service.register(make_device())
    with pytest.raises(DeviceAlreadyExistsError):
        service.register(make_device())


def test_missing_device(service: DeviceService) -> None:
    with pytest.raises(DeviceNotFoundError):
        service.get("missing")
    with pytest.raises(DeviceNotFoundError):
        service.update_status("missing", "offline")


def test_initial_offline_registration_has_no_alert(service: DeviceService) -> None:
    service.register(make_device("offline"))
    assert service.list_alerts() == []


def test_offline_transition_and_repeated_update(service: DeviceService) -> None:
    service.register(make_device())
    assert service.update_status("RTR-101", "offline").status == "offline"
    alerts = service.list_alerts()
    assert len(alerts) == 1
    assert alerts[0].device_id == "RTR-101"
    assert "offline" in alerts[0].message
    assert alerts[0].timestamp.utcoffset() == timezone.utc.utcoffset(None)
    service.update_status("RTR-101", "offline")
    assert len(service.list_alerts()) == 1
    service.update_status("RTR-101", "online")
    service.update_status("RTR-101", "offline")
    assert len(service.list_alerts()) == 2


def test_repository_returns_copies(service: DeviceService) -> None:
    registered = service.register(make_device())
    registered.name = "Changed"
    assert service.get("RTR-101").name == "Branch Router"
    listed = service.list()
    listed[0].name = "Changed again"
    assert service.get("RTR-101").name == "Branch Router"
    service.update_status("RTR-101", "offline")
    alerts = service.list_alerts()
    alerts[0].message = "Changed"
    assert service.list_alerts()[0].message != "Changed"


def test_empty_device_summary(service: DeviceService) -> None:
    assert service.get_device_summary().model_dump() == {
        "total_devices": 0,
        "online_count": 0,
        "offline_count": 0,
        "device_types": [],
    }


def test_populated_device_summary(service: DeviceService) -> None:
    service.register(make_device(device_id="RTR-101", device_type="router"))
    service.register(make_device(device_id="SW-102", device_type="switch"))
    service.register(make_device(device_id="RTR-103", device_type="router", status="offline"))

    summary = service.get_device_summary()
    assert summary.total_devices == 3
    assert summary.online_count == 2
    assert summary.offline_count == 1
    assert summary.device_types == ["router", "switch"]


def test_simulated_probe() -> None:
    result = asyncio.run(simulate_device_probe("RTR-101"))
    assert result == {"device_id": "RTR-101", "reachable": True, "simulated": True}