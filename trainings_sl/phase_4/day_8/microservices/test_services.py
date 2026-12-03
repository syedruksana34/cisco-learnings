import httpx
import pytest
from fastapi.testclient import TestClient

import api_gateway
import client_service
import database_service


def test_database_create_list_and_lookup(tmp_path, monkeypatch):
    monkeypatch.setattr(database_service, "DATABASE_PATH", tmp_path / "employees.db")
    with TestClient(database_service.app) as client:
        created = client.post(
            "/employees", json={"name": "Asha", "department": "Engineering"}
        )
        assert created.status_code == 201
        employee = created.json()
        assert employee == {"id": 1, "name": "Asha", "department": "Engineering"}
        assert client.get("/employees").json() == [employee]
        assert client.get("/employees/1").json() == employee
        assert client.get("/employees/999").status_code == 404
        assert client.post("/employees", json={"name": "", "department": "IT"}).status_code == 422

    with TestClient(database_service.app) as client:
        assert client.get("/employees/1").json() == employee


def test_client_fetches_from_database_service(tmp_path, monkeypatch):
    monkeypatch.setattr(database_service, "DATABASE_PATH", tmp_path / "employees.db")
    with TestClient(database_service.app) as database:
        employee = database.post(
            "/employees", json={"name": "Asha", "department": "Engineering"}
        ).json()

        def forward(request):
            assert request.url.host == "database"
            response = database.request(request.method, request.url.path)
            return httpx.Response(response.status_code, json=response.json())

        upstream = httpx.AsyncClient(
            base_url="http://database", transport=httpx.MockTransport(forward)
        )
        client_service.app.dependency_overrides[client_service.get_client] = lambda: upstream
        try:
            with TestClient(client_service.app) as client:
                assert client.get("/employees").json() == [employee]
                assert client.get(f"/employees/{employee['id']}").json() == employee
                assert client.get("/employees/999").status_code == 404
        finally:
            client_service.app.dependency_overrides.clear()


@pytest.mark.parametrize(
    ("outcome", "expected_status"),
    [
        (httpx.ConnectError("unavailable"), 503),
        (httpx.ReadTimeout("timeout"), 504),
        (httpx.Response(500), 502),
        (httpx.Response(200, content=b"not json"), 502),
    ],
)
def test_client_reports_upstream_errors(outcome, expected_status):
    def respond(request):
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    upstream = httpx.AsyncClient(
        base_url="http://database", transport=httpx.MockTransport(respond)
    )
    client_service.app.dependency_overrides[client_service.get_client] = lambda: upstream
    try:
        with TestClient(client_service.app) as client:
            assert client.get("/employees").status_code == expected_status
    finally:
        client_service.app.dependency_overrides.clear()


def test_gateway_routes_requests_and_preserves_responses():
    seen = []

    def respond(request):
        seen.append(request)
        if request.method == "POST":
            return httpx.Response(201, json={"id": 1}, headers={"x-service": "database"})
        return httpx.Response(404, json={"detail": "Employee not found"})

    with TestClient(api_gateway.app) as client:
        client.app.state.http_client = httpx.AsyncClient(transport=httpx.MockTransport(respond))
        created = client.post(
            "/database/employees?tag=a&tag=b",
            json={"name": "Asha", "department": "Engineering"},
        )
        assert created.status_code == 201
        assert created.json() == {"id": 1}
        assert created.headers["x-service"] == "database"
        assert str(seen[0].url) == "http://127.0.0.1:8001/employees?tag=a&tag=b"
        assert seen[0].read() == b'{"name":"Asha","department":"Engineering"}'
        missing = client.get("/client/employees/999")
        assert missing.status_code == 404
        assert missing.json() == {"detail": "Employee not found"}
        assert str(seen[1].url) == "http://127.0.0.1:8002/employees/999"
        assert client.get("/unknown/employees").status_code == 404
        assert len(seen) == 2


def test_gateway_root_lists_employee_routes():
    with TestClient(api_gateway.app) as client:
        response = client.get("/")
        assert response.status_code == 200
        assert response.json()["database_employees"] == "/database/employees"
        assert response.json()["client_employees"] == "/client/employees"


@pytest.mark.parametrize(
    ("error", "expected_status"),
    [(httpx.ConnectError("unavailable"), 503), (httpx.ReadTimeout("timeout"), 504)],
)
def test_gateway_reports_connection_errors(error, expected_status):
    def respond(request):
        raise error

    with TestClient(api_gateway.app) as client:
        client.app.state.http_client = httpx.AsyncClient(transport=httpx.MockTransport(respond))
        response = client.get("/database/employees")
        assert response.status_code == expected_status
