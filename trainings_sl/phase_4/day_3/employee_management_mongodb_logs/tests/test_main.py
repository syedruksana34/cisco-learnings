import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

TEST_DATABASE = f"employee_management_logs_test_{uuid4().hex}"
os.environ["MONGODB_DATABASE"] = TEST_DATABASE

from main import LOG_FILE, app, employees, mongo_client


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        employees.delete_many({})
        yield test_client


def employee_payload(**changes):
    return {
        "full_name": "Asha Patel",
        "email": "asha@example.com",
        "department": "Engineering",
        "job_title": "Developer",
        "salary": 82000,
        **changes,
    }


def test_employee_crud_search_and_audit_log(client):
    created = client.post("/api/employees", json=employee_payload())
    assert created.status_code == 201
    employee = created.json()

    assert client.get("/api/employees?q=engineer").json()[0]["id"] == employee["id"]
    updated = client.put(
        f"/api/employees/{employee['id']}",
        json=employee_payload(job_title="Senior Developer", salary=95000),
    )
    assert updated.status_code == 200
    assert updated.json()["job_title"] == "Senior Developer"
    assert client.delete(f"/api/employees/{employee['id']}").status_code == 204
    assert client.get(f"/api/employees/{employee['id']}").status_code == 404

    logs = LOG_FILE.read_text(encoding="utf-8")
    assert "employee_created" in logs
    assert "employee_updated" in logs
    assert "employee_deleted" in logs
    assert "asha@example.com" not in logs
    assert "Asha Patel" not in logs


def test_duplicate_email_is_rejected(client):
    assert client.post("/api/employees", json=employee_payload()).status_code == 201
    duplicate = client.post("/api/employees", json=employee_payload(email="ASHA@example.com"))
    assert duplicate.status_code == 409


def test_invalid_employee_is_rejected(client):
    response = client.post("/api/employees", json=employee_payload(salary=-1))
    assert response.status_code == 422


def test_health_reports_database(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["database"] == TEST_DATABASE


def teardown_module():
    mongo_client.drop_database(TEST_DATABASE)
    mongo_client.close()
