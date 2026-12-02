from collections.abc import Generator, Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re

import pytest
import structlog
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.db.models import AlertRow, DeviceRow
from app.logging_config import configure_logging
from app.main import create_app
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DEFAULT_PAGE_SIZE
from scripts.seed_devices import DEMO_DEVICES, seed_devices
from scripts.seed_demo_alerts import DEMO_ALERTS, seed_demo_alerts
from scripts.cleanup_demo_alerts import cleanup_demo_alerts


@pytest.fixture
def client(tmp_path) -> Generator[TestClient, None, None]:
    database_url = f"sqlite:///{tmp_path / 'test.db'}"
    with _client_for_database(
        database_url,
        log_file=tmp_path / "test.jsonl",
    ) as test_client:
        yield test_client


@contextmanager
def _client_for_database(
    database_url: str,
    raise_server_exceptions: bool = True,
    log_file: Path | None = None,
) -> Iterator[TestClient]:
    if log_file is None:
        database_path = Path(database_url.removeprefix("sqlite:///"))
        log_file = database_path.with_suffix(".jsonl")
    application = create_app(database_url, log_file=log_file)

    def override_get_session() -> Generator[Session, None, None]:
        session = application.state.session_factory()
        try:
            yield session
            session.commit()
        except BaseException:
            session.rollback()
            raise
        finally:
            session.close()

    application.dependency_overrides[get_session] = override_get_session
    try:
        with TestClient(
            application,
            raise_server_exceptions=raise_server_exceptions,
        ) as test_client:
            yield test_client
    finally:
        application.dependency_overrides.clear()


def device_payload(device_id: str = "RTR-101") -> dict[str, str]:
    return {
        "device_id": device_id,
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
        "status": "online",
    }


def read_log_events(log_file: Path) -> list[dict[str, object]]:
    if not log_file.exists():
        return []
    return [json.loads(line) for line in log_file.read_text().splitlines()]


def test_api_preserves_create_read_update_errors_and_validation(
    client: TestClient,
) -> None:
    created = client.post("/devices", json=device_payload())
    assert created.status_code == 201
    assert client.get("/devices/RTR-101").json()["device_id"] == "RTR-101"
    assert client.post("/devices", json=device_payload()).status_code == 409
    assert client.get("/devices/missing").status_code == 404
    assert client.post(
        "/devices", json={**device_payload("RTR-BAD"), "ip_address": "not-ip"}
    ).status_code == 422


def test_data_persists_across_app_restarts(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'restart.db'}"
    with _client_for_database(database_url) as first_client:
        assert first_client.post("/devices", json=device_payload()).status_code == 201

    with _client_for_database(database_url) as restarted_client:
        response = restarted_client.get("/devices/RTR-101")
        assert response.json()["device_id"] == "RTR-101"


def test_list_filters_sort_and_pagination(client: TestClient) -> None:
    with client.app.state.session_factory.begin() as session:
        for index in reversed(range(60)):
            session.add(DeviceRow(
                device_id=f"ID-{index:03d}",
                name=f"{'Cisco' if index % 2 == 0 else 'Office'} {index}",
                device_type="router" if index % 2 == 0 else "switch",
                ip_address=f"192.168.1.{index + 1}",
                status="online" if index % 3 else "offline",
            ))

    all_devices = client.get("/devices", headers={"X-Request-ID": "filter-test"})
    assert all_devices.headers["X-Request-ID"] == "filter-test"
    ids = [device["device_id"] for device in all_devices.json()]
    assert ids == [f"ID-{index:03d}" for index in range(60)]
    assert [device["device_id"] for device in client.get(
        "/devices", params={"limit": 5, "offset": 5}
    ).json()] == ids[5:10]
    assert len(client.get("/devices", params={"offset": 1}).json()) == DEFAULT_PAGE_SIZE

    filtered = client.get("/devices", params={
        "status": "offline", "device_type": "router", "search": "cIsCo"
    }).json()
    assert [device["device_id"] for device in filtered] == ids[::6]

    for params in ({"limit": 0}, {"limit": 101}, {"offset": -1}):
        response = client.get("/devices", params=params)
        assert response.status_code == 422
        assert response.headers["X-Request-ID"]


def test_seed_preserves_existing_and_is_idempotent(client: TestClient) -> None:
    with client.app.state.session_factory.begin() as session:
        session.add(DeviceRow(
            device_id="existing-uuid-like-id",
            name="Original Device",
            device_type="router",
            ip_address="192.168.1.1",
            status="online",
        ))
        assert seed_devices(session) == (15, 0)
    with client.app.state.session_factory.begin() as session:
        assert seed_devices(session) == (0, 15)

    devices = client.get("/devices").json()
    assert len(devices) == 16
    original = next(item for item in devices if item["device_id"] == "existing-uuid-like-id")
    assert original["name"] == "Original Device"
    assert {
        (item["name"], item["device_type"], item["ip_address"], item["status"])
        for item in devices if item["device_id"] != "existing-uuid-like-id"
    } == set(DEMO_DEVICES)
    assert sum(item["status"] == "online" for item in devices) == 12
    assert sum(item["status"] == "offline" for item in devices) == 4


def test_seed_skips_existing_name_or_ip_without_changing_it(client: TestClient) -> None:
    with client.app.state.session_factory.begin() as session:
        session.add_all([
            DeviceRow(device_id="keep-name", name=DEMO_DEVICES[0][0],
                      device_type="server", ip_address="192.168.1.20", status="offline"),
            DeviceRow(device_id="keep-ip", name="Another device",
                      device_type="server", ip_address=DEMO_DEVICES[1][2], status="online"),
        ])
        assert seed_devices(session) == (13, 2)
    devices = {item["device_id"]: item for item in client.get("/devices").json()}
    assert devices["keep-name"]["status"] == "offline"
    assert devices["keep-ip"]["name"] == "Another device"


def test_offline_transition_persists_exactly_one_alert_and_probe_is_read_only(
    client: TestClient,
) -> None:
    assert client.post("/devices", json=device_payload()).status_code == 201

    first_update = client.patch(
        "/devices/RTR-101/status", json={"status": "offline"}
    )
    assert first_update.status_code == 200
    assert first_update.json()["status"] == "offline"
    assert len(client.get("/alerts").json()) == 1

    assert client.patch(
        "/devices/RTR-101/status", json={"status": "offline"}
    ).status_code == 200
    assert len(client.get("/alerts").json()) == 1

    summary = client.get("/devices/summary").json()
    assert summary["total_devices"] == 1
    assert summary["offline_count"] == 1
    assert client.get("/devices/RTR-101/probe").json()["simulated"] is True
    assert client.get("/devices/RTR-101").json()["status"] == "offline"
    assert len(client.get("/alerts").json()) == 1


def test_status_and_alert_roll_back_together_on_failure(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert client.post("/devices", json=device_payload()).status_code == 201
    save_alert = SQLAlchemyDeviceRepository.save_alert

    def save_then_fail(
        repository: SQLAlchemyDeviceRepository, alert
    ):
        save_alert(repository, alert)
        raise RuntimeError("injected test failure")

    monkeypatch.setattr(SQLAlchemyDeviceRepository, "save_alert", save_then_fail)

    with pytest.raises(RuntimeError, match="injected test failure"):
        client.patch("/devices/RTR-101/status", json={"status": "offline"})

    assert client.get("/devices/RTR-101").json()["status"] == "online"
    assert client.get("/alerts").json() == []


def test_request_ids_are_generated_accepted_and_validated(client: TestClient) -> None:
    generated = client.get("/health").headers["x-request-id"]
    assert re.fullmatch(r"[a-f0-9]{32}", generated)

    supplied = client.get(
        "/health", headers={"X-Request-ID": "lab-trace-101"}
    ).headers["x-request-id"]
    assert supplied == "lab-trace-101"

    invalid = client.get(
        "/health", headers={"X-Request-ID": "unsafe request id"}
    ).headers["x-request-id"]
    assert re.fullmatch(r"[a-f0-9]{32}", invalid)
    assert invalid != "unsafe request id"


def test_registration_and_status_events_share_request_id(
    client: TestClient,
    tmp_path,
) -> None:
    request_id = "lab-trace-201"
    response = client.post(
        "/devices",
        json=device_payload(),
        headers={"X-Request-ID": request_id},
    )
    assert response.status_code == 201
    assert response.headers["x-request-id"] == request_id

    registration_events = [
        event
        for event in read_log_events(tmp_path / "test.jsonl")
        if event.get("request_id") == request_id
    ]
    for event_name in ("device_registration_requested", "device_registered"):
        event = next(
            event
            for event in registration_events
            if event["event"] == event_name
        )
        assert event["device_id"] == "RTR-101"
        assert event["request_id"] == request_id
        assert event["level"] == "info"
        assert event["timestamp"]

    response = client.patch(
        "/devices/RTR-101/status",
        json={"status": "offline"},
        headers={"X-Request-ID": request_id},
    )
    assert response.status_code == 200
    assert response.headers["x-request-id"] == request_id

    status_events = [
        event
        for event in read_log_events(tmp_path / "test.jsonl")
        if event.get("request_id") == request_id
        and event.get("event") not in {
            "device_registration_requested",
            "device_registered",
        }
    ]
    correlated_events = {
        event["event"]: event
        for event in status_events
        if event.get("event") in {"device_status_changed", "offline_alert_created"}
    }
    assert set(correlated_events) == {"device_status_changed", "offline_alert_created"}
    assert all(event["request_id"] == request_id for event in correlated_events.values())
    assert any(
        event["event"] == "request_completed" and event["status_code"] == 200
        for event in status_events
    )

    assert client.patch(
        "/devices/RTR-101/status",
        json={"status": "offline"},
        headers={"X-Request-ID": request_id},
    ).status_code == 200
    assert len(client.get("/alerts").json()) == 1


def test_domain_not_found_logs_one_warning_and_completion(
    client: TestClient,
    tmp_path,
) -> None:
    response = client.get(
        "/devices/UNKNOWN-404",
        headers={"X-Request-ID": "lab-trace-404"},
    )
    assert response.status_code == 404
    assert response.headers["x-request-id"] == "lab-trace-404"

    events = [
        event
        for event in read_log_events(tmp_path / "test.jsonl")
        if event.get("request_id") == "lab-trace-404"
    ]
    warnings = [event for event in events if event["level"] == "warning"]
    assert len(warnings) == 1
    assert warnings[0]["event"] == "device_not_found"
    assert warnings[0]["error_type"] == "DeviceNotFoundError"
    assert warnings[0]["device_id"] == "UNKNOWN-404"
    completion = next(event for event in events if event["event"] == "request_completed")
    assert completion["status_code"] == 404
    assert "?" not in completion["path"]


def test_domain_conflict_logs_one_warning(
    client: TestClient,
    tmp_path,
) -> None:
    assert client.post("/devices", json=device_payload()).status_code == 201

    response = client.post(
        "/devices",
        json=device_payload(),
        headers={"X-Request-ID": "lab-trace-409"},
    )
    assert response.status_code == 409
    assert response.headers["x-request-id"] == "lab-trace-409"

    events = [
        event
        for event in read_log_events(tmp_path / "test.jsonl")
        if event.get("request_id") == "lab-trace-409"
    ]
    warnings = [event for event in events if event["level"] == "warning"]
    assert len(warnings) == 1
    assert warnings[0]["event"] == "device_already_exists"
    assert warnings[0]["error_type"] == "DeviceAlreadyExistsError"
    assert warnings[0]["device_id"] == "RTR-101"
    assert any(
        event["event"] == "request_completed" and event["status_code"] == 409
        for event in events
    )


def test_sensitive_fields_are_redacted_in_rendered_json(
    tmp_path,
) -> None:
    log_file = tmp_path / "redaction.jsonl"
    configure_logging(log_file)
    logger = structlog.get_logger("netpulse.tests.redaction")
    logger.info(
        "redaction_demo",
        token="DEMO-DO-NOT-USE",
        PASSWORD="DEMO-PASSWORD-DO-NOT-USE",
        Api_Key="DEMO-API-KEY-DO-NOT-USE",
        Authorization="DEMO-AUTH-DO-NOT-USE",
        SeCrEt="DEMO-SECRET-DO-NOT-USE",
        device_id="RTR-TEST",
    )

    output = log_file.read_text()
    for fake_secret in (
        "DEMO-DO-NOT-USE",
        "DEMO-PASSWORD-DO-NOT-USE",
        "DEMO-API-KEY-DO-NOT-USE",
        "DEMO-AUTH-DO-NOT-USE",
        "DEMO-SECRET-DO-NOT-USE",
    ):
        assert fake_secret not in output
    assert '"token": "***"' in output
    assert '"PASSWORD": "***"' in output
    assert '"Api_Key": "***"' in output
    assert '"Authorization": "***"' in output
    assert '"SeCrEt": "***"' in output
    assert '"device_id": "RTR-TEST"' in output


def test_unexpected_error_is_safely_logged_and_correlated(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_url = f"sqlite:///{tmp_path / 'error.db'}"
    log_file = tmp_path / "error.jsonl"

    def fail_list_devices(repository: SQLAlchemyDeviceRepository):
        raise RuntimeError("secret-value-must-not-be-logged")

    monkeypatch.setattr(
        SQLAlchemyDeviceRepository,
        "list_devices",
        fail_list_devices,
    )
    with _client_for_database(
        database_url,
        raise_server_exceptions=False,
        log_file=log_file,
    ) as error_client:
        response = error_client.get(
            "/devices",
            headers={"X-Request-ID": "lab-trace-500"},
        )

    assert response.status_code == 500
    assert response.headers["x-request-id"] == "lab-trace-500"
    output = log_file.read_text()
    assert "secret-value-must-not-be-logged" not in output
    events = [json.loads(line) for line in output.splitlines()]
    error_events = [event for event in events if event["event"] == "request_failed"]
    assert len(error_events) == 1
    assert error_events[0]["level"] == "error"
    assert error_events[0]["error_type"] == "RuntimeError"
    assert error_events[0]["stack_trace"]
    assert error_events[0]["request_id"] == "lab-trace-500"
    completions = [event for event in events if event["event"] == "request_completed"]
    assert len(completions) == 1
    assert completions[0]["status_code"] == 500


def test_device_analytics_groups_joins_repeats_and_returns_latest_alerts(
    client: TestClient,
) -> None:
    with client.app.state.session_factory.begin() as session:
        session.add_all(
            [
                DeviceRow(
                    device_id="RTR-A",
                    name="Core Router",
                    device_type="router",
                    ip_address="192.168.10.1",
                    status="online",
                ),
                DeviceRow(
                    device_id="RTR-B",
                    name="Branch Router",
                    device_type="router",
                    ip_address="192.168.10.2",
                    status="offline",
                ),
                DeviceRow(
                    device_id="SW-A",
                    name="Access Switch",
                    device_type="switch",
                    ip_address="192.168.10.3",
                    status="offline",
                ),
            ]
        )
        timestamp = datetime(2026, 1, 1, tzinfo=timezone.utc)
        session.add_all(
            [
                AlertRow(
                    device_id="RTR-A",
                    message="Earlier router alert",
                    timestamp=timestamp,
                ),
                AlertRow(
                    device_id="RTR-A",
                    message="Latest router alert",
                    timestamp=timestamp + timedelta(minutes=1),
                ),
                AlertRow(
                    device_id="RTR-B",
                    message="Branch router alert",
                    timestamp=timestamp + timedelta(minutes=2),
                ),
            ]
        )

    response = client.get(
        "/analytics/devices",
        headers={"X-Request-ID": "analytics-test"},
    )
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "analytics-test"
    analytics = response.json()
    assert (
        analytics["total_devices"],
        analytics["online_devices"],
        analytics["offline_devices"],
    ) == (3, 1, 2)
    assert analytics["device_type_counts"] == [
        {
            "device_type": "router",
            "total_count": 2,
            "online_count": 1,
            "offline_count": 1,
        },
        {
            "device_type": "switch",
            "total_count": 1,
            "online_count": 0,
            "offline_count": 1,
        },
        {
            "device_type": "server",
            "total_count": 0,
            "online_count": 0,
            "offline_count": 0,
        },
    ]
    assert analytics["total_alerts"] == 3
    assert analytics["alert_counts_per_device"] == [
        {"device_id": "RTR-A", "device_name": "Core Router", "alert_count": 2},
        {"device_id": "RTR-B", "device_name": "Branch Router", "alert_count": 1},
        {"device_id": "SW-A", "device_name": "Access Switch", "alert_count": 0},
    ]
    assert analytics["repeated_alert_devices"] == [
        {"device_id": "RTR-A", "device_name": "Core Router", "alert_count": 2}
    ]
    assert [alert["message"] for alert in analytics["latest_alerts"]] == [
        "Branch router alert",
        "Latest router alert",
    ]


def test_device_analytics_returns_zero_counts_for_empty_database(
    client: TestClient,
) -> None:
    response = client.get("/analytics/devices")
    assert response.status_code == 200
    assert response.json() == {
        "total_devices": 0,
        "online_devices": 0,
        "offline_devices": 0,
        "device_type_counts": [
            {
                "device_type": "router",
                "total_count": 0,
                "online_count": 0,
                "offline_count": 0,
            },
            {
                "device_type": "switch",
                "total_count": 0,
                "online_count": 0,
                "offline_count": 0,
            },
            {
                "device_type": "server",
                "total_count": 0,
                "online_count": 0,
                "offline_count": 0,
            },
        ],
        "total_alerts": 0,
        "alert_counts_per_device": [],
        "repeated_alert_devices": [],
        "latest_alerts": [],
    }


def test_demo_alert_seed_is_idempotent_and_cleanup_is_scoped(
    client: TestClient,
) -> None:
    with client.app.state.session_factory.begin() as session:
        session.add_all(
            [
                DeviceRow(
                    device_id="core-router",
                    name="Cisco-Core-Router-01",
                    device_type="router",
                    ip_address="192.168.10.10",
                    status="online",
                ),
                DeviceRow(
                    device_id="branch-router",
                    name="Branch-Router-02",
                    device_type="router",
                    ip_address="192.168.10.11",
                    status="offline",
                ),
            ]
        )
        session.add(
            AlertRow(
                device_id="core-router",
                message="Existing non-demo alert",
                timestamp=datetime.now(timezone.utc),
            )
        )
        assert seed_demo_alerts(session)[:2] == (3, 0)
    with client.app.state.session_factory.begin() as session:
        assert seed_demo_alerts(session) == (0, 3, [])
        assert cleanup_demo_alerts(session) == 3

    alerts = client.get("/alerts").json()
    assert [alert["message"] for alert in alerts] == ["Existing non-demo alert"]
    assert len(DEMO_ALERTS) == 3