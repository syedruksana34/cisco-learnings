# NetPulse

A small device-monitoring API for an architecture exercise. It does not ping real devices or persist data; all devices and alerts disappear when the application process restarts.

## Capstone progression

Hands-on 2 extends `netpulse_project_1` from Hands-on 1 rather than rebuilding it. It preserves the original endpoints, in-memory repository, and online-to-offline alert rule, then adds a repository protocol, device summary, centralized domain-error handling, and a simulated async probe with a concurrency demo. The next capstone, Hands-on 3, will replace in-memory storage with SQLAlchemy and SQLite; persistence is not part of this project.

## Setup and run

From the `NetPulse` project root, create and select a Python virtual environment in VS Code:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

On Windows, activate with `.venv\Scripts\activate` instead. Select `.venv` using VS Code's **Python: Select Interpreter** command. Open http://127.0.0.1:8000/docs for Swagger UI, or http://127.0.0.1:8000/openapi.json for the generated contract.

Run the isolated tests from the project root:

```bash
python -m pytest -q
```

## Swagger walkthrough

Restart the server for a clean in-memory state. In Swagger at `/docs`, use **POST /devices** twice with these request bodies (each should return 201):

```json
{
  "device_id": "RTR-101",
  "name": "Branch Router",
  "device_type": "router",
  "ip_address": "192.168.10.1",
  "status": "online"
}
```

```json
{
  "device_id": "SW-102",
  "name": "Floor Switch",
  "device_type": "switch",
  "ip_address": "192.168.10.2",
  "status": "online"
}
```

`GET /devices/summary` should report two devices, both online, and `device_types` as `["router", "switch"]`. In **PATCH /devices/{device_id}/status**, use `RTR-101` and `{"status":"offline"}`. The summary should then show one online and one offline device. `GET /alerts` returns one alert; repeat the same PATCH and confirm the alert count stays at one. `GET /devices/RTR-101/probe` returns a simulated reachable result and must not change the device status or alert count. Registering `RTR-101` again returns 409; an unknown device returns 404, and invalid request fields return 422.

These are walkthrough inputs, not preloaded application data. The repository starts empty whenever the server process starts.

## Hands-on 2 additions

`GET /devices/summary` reports device counts and sorted unique device types. Domain errors are mapped centrally to 409 and 404 responses, while request validation remains FastAPI's 422 response. `GET /devices/{device_id}/probe` performs a deterministic simulated asynchronous wait and does not change device status or alerts.

Run the sequential-versus-concurrent wait demonstration from the project root:

```bash
python -m examples.async_probe_demo
```

All data remains in memory. Restarting Uvicorn resets registered devices and alerts; no database or external device checks are used.

## Architecture

NetPulse is a modular monolith: its layers are part of one deployable application. Routes handle HTTP; the service enforces duplicate and missing-device rules and detects status transitions. The repository owns the in-memory data and returns copies, while the `DeviceRepository` protocol describes its contract. The event function records an alert through the repository for each online-to-offline transition. A future database repository can implement the same methods and be injected into the service without changing its business rules.

FastAPI generates `/openapi.json` from route declarations, response codes, and Pydantic models; Swagger UI uses that schema to display the eight API endpoints, examples, and validation rules.