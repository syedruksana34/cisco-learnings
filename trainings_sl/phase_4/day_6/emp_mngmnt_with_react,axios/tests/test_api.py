import mongomock
import pytest
from fastapi.testclient import TestClient
from pymongo.errors import AutoReconnect

from main import create_app


@pytest.fixture
def client():
    collection = mongomock.MongoClient().test_db.employees
    with TestClient(create_app(collection)) as test_client:
        yield test_client


def employee(**changes):
    return {"emp_id": 1, "ename": "Asha", "salary": 50000, "design": "Developer", **changes}


def test_employee_crud_and_delete_all(client):
    assert client.get("/api/employees").json() == []
    created = client.post("/api/employees", json=employee(ename=" Asha "))
    assert created.status_code == 201
    assert created.json() == employee()
    assert client.post("/api/employees", json=employee(emp_id=2)).status_code == 201
    assert [item["emp_id"] for item in client.get("/api/employees").json()] == [1, 2]
    assert client.get("/api/employees/1").json() == employee()

    updated = client.put("/api/employees/1", json=employee(salary=60000, design="Senior Developer"))
    assert updated.status_code == 200
    assert updated.json()["salary"] == 60000
    assert client.get("/api/employees/1").json()["design"] == "Senior Developer"
    assert client.delete("/api/employees/1").status_code == 204
    assert client.get("/api/employees/1").status_code == 404
    assert client.delete("/api/employees").json() == {"deleted_count": 1}
    assert client.delete("/api/employees").json() == {"deleted_count": 0}
    assert client.get("/api/employees").json() == []


def test_duplicate_missing_and_mismatched_ids(client):
    assert client.post("/api/employees", json=employee()).status_code == 201
    assert client.post("/api/employees", json=employee()).status_code == 409
    assert client.put("/api/employees/1", json=employee(emp_id=2)).status_code == 400
    assert client.put("/api/employees/2", json=employee(emp_id=2)).status_code == 404
    assert client.delete("/api/employees/2").status_code == 404
    assert client.get("/api/employees/0").status_code == 422


@pytest.mark.parametrize(
    "changes",
    [
        {"emp_id": 0},
        {"emp_id": "1"},
        {"ename": "  "},
        {"design": "x"},
        {"salary": -1},
        {"salary": "100"},
        {"unexpected": True},
    ],
)
def test_invalid_employees_are_rejected(client, changes):
    assert client.post("/api/employees", json=employee(**changes)).status_code == 422
    assert client.get("/api/employees").json() == []


def test_database_failure_is_reported(client, monkeypatch):
    collection = client.app.state.employees

    def fail(*args, **kwargs):
        raise AutoReconnect("database unavailable")

    monkeypatch.setattr(collection, "find", fail)
    response = client.get("/api/employees")
    assert response.status_code == 503
    assert response.json() == {"detail": "MongoDB is unavailable"}
