import json
import re

import pytest
import structlog
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base, create_session_dependency, get_session
from app.logging_config import configure_logging
from app.main import create_app


@pytest.fixture
def client(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'logging.db'}",
        connect_args={"check_same_thread": False},
    )
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    app = create_app(lambda: Base.metadata.create_all(bind=engine))

    @app.get("/_test/unexpected-error")
    def unexpected_error():
        raise RuntimeError("DEMO-NEVER-LOG-RAW")

    app.dependency_overrides[get_session] = create_session_dependency(session_factory)
    try:
        with TestClient(app, raise_server_exceptions=False) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def parse_json_events(output: str) -> list[dict[str, object]]:
    events = []
    for line in output.splitlines():
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            events.append(value)
    return events


def test_generated_supplied_and_invalid_request_ids(client) -> None:
    generated = client.get("/health")
    assert re.fullmatch(r"[a-f0-9]{32}", generated.headers["X-Request-ID"])

    supplied = client.get("/health", headers={"X-Request-ID": "lab-trace-101"})
    assert supplied.headers["X-Request-ID"] == "lab-trace-101"

    invalid = client.get("/health", headers={"X-Request-ID": "invalid/id?secret=1"})
    assert re.fullmatch(r"[a-f0-9]{32}", invalid.headers["X-Request-ID"])
    assert invalid.headers["X-Request-ID"] != "invalid/id?secret=1"


def test_request_id_correlates_offline_alert_workflow(client, capfd) -> None:
    device = {
        "device_id": "RTR-TRACE-401",
        "name": "Trace Router",
        "device_type": "router",
        "ip_address": "192.168.40.1",
        "status": "online",
    }
    assert client.post(
        "/devices", json=device, headers={"X-Request-ID": "lab-trace-register"}
    ).status_code == 201
    capfd.readouterr()

    response = client.patch(
        "/devices/RTR-TRACE-401/status",
        json={"status": "offline"},
        headers={"X-Request-ID": "lab-trace-401"},
    )
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "lab-trace-401"
    events = parse_json_events(capfd.readouterr().out)
    correlated = [event for event in events if event.get("request_id") == "lab-trace-401"]
    names = {event.get("event") for event in correlated}
    assert {"device_status_changed", "offline_alert_created", "request_completed"} <= names
    for event in correlated:
        assert event["level"] == "info"
        assert event["timestamp"]
    completion = next(event for event in correlated if event["event"] == "request_completed")
    assert completion["status_code"] == 200
    assert completion["path"] == "/devices/{device_id}/status"

    repeated = client.patch(
        "/devices/RTR-TRACE-401/status",
        json={"status": "offline"},
        headers={"X-Request-ID": "lab-trace-repeat"},
    )
    assert repeated.status_code == 200
    repeated_events = parse_json_events(capfd.readouterr().out)
    assert not any(event.get("event") == "offline_alert_created" for event in repeated_events)
    assert len(client.get("/alerts").json()) == 1


def test_missing_device_logs_one_warning_and_completion(client, capfd) -> None:
    response = client.get(
        "/devices/unknown-404", headers={"X-Request-ID": "lab-trace-301"}
    )
    assert response.status_code == 404
    assert response.headers["X-Request-ID"] == "lab-trace-301"
    events = [
        event
        for event in parse_json_events(capfd.readouterr().out)
        if event.get("request_id") == "lab-trace-301"
    ]
    warnings = [event for event in events if event.get("level") == "warning"]
    assert len(warnings) == 1
    assert warnings[0]["event"] == "device_not_found"
    assert warnings[0]["error_type"] == "DeviceNotFoundError"
    assert warnings[0]["device_id"] == "unknown-404"
    completion = next(event for event in events if event["event"] == "request_completed")
    assert completion["status_code"] == 404


def test_request_completion_excludes_query_string(client, capfd) -> None:
    response = client.get("/health?token=DEMO-QUERY-SECRET")
    assert response.status_code == 200
    output = capfd.readouterr().out
    assert "DEMO-QUERY-SECRET" not in output
    completion = next(
        event for event in parse_json_events(output) if event.get("event") == "request_completed"
    )
    assert completion["path"] == "/health"


def test_unexpected_error_has_safe_trace_and_request_id(client, capfd) -> None:
    response = client.get(
        "/_test/unexpected-error", headers={"X-Request-ID": "lab-trace-500"}
    )
    assert response.status_code == 500
    assert response.headers["X-Request-ID"] == "lab-trace-500"
    output = capfd.readouterr().out
    assert "DEMO-NEVER-LOG-RAW" not in output
    events = parse_json_events(output)
    failure = next(event for event in events if event.get("event") == "request_failed")
    assert failure["request_id"] == "lab-trace-500"
    assert failure["level"] == "error"
    assert failure["error_type"] == "RuntimeError"
    assert failure["stack_trace"]
    completion = next(event for event in events if event.get("event") == "request_completed")
    assert completion["status_code"] == 500


def test_redaction_masks_sensitive_fields_in_rendered_json(client, capfd) -> None:
    configure_logging()
    logger = structlog.get_logger("app.tests.redaction")
    logger.warning(
        "redaction_check",
        ToKeN="DEMO-DO-NOT-USE",
        API_KEY="DEMO-KEY-DO-NOT-USE",
        PassWord="DEMO-PASSWORD-DO-NOT-USE",
        Authorization="DEMO-AUTH-DO-NOT-USE",
        Secret="DEMO-SECRET-DO-NOT-USE",
        metadata={"secret": "DEMO-NESTED-DO-NOT-USE"},
        device_id="RTR-TEST",
    )

    output = capfd.readouterr().out
    assert "DEMO-DO-NOT-USE" not in output
    assert "DEMO-KEY-DO-NOT-USE" not in output
    assert "DEMO-PASSWORD-DO-NOT-USE" not in output
    assert "DEMO-AUTH-DO-NOT-USE" not in output
    assert "DEMO-SECRET-DO-NOT-USE" not in output
    assert "DEMO-NESTED-DO-NOT-USE" not in output
    event = next(event for event in parse_json_events(output) if event["event"] == "redaction_check")
    assert event["ToKeN"] == "***"
    assert event["API_KEY"] == "***"
    assert event["PassWord"] == "***"
    assert event["Authorization"] == "***"
    assert event["Secret"] == "***"
    assert event["metadata"] == {"secret": "***"}
    assert event["device_id"] == "RTR-TEST"