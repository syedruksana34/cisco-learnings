# NetPulse

A small device-monitoring API for an architecture exercise. It does not ping real devices. Devices and alerts are stored in the local SQLite database `netpulse.db` and survive application restarts.

## Capstone progression

Hands-on 3 extends `netpulse_project_2` from Hands-on 2 rather than rebuilding it. It preserves the eight API endpoints, service rules, repository protocol, centralized errors, and simulated probe, while replacing the runtime in-memory storage with SQLAlchemy and SQLite. The next capstone, Hands-on 4, covers structured logging and request tracing; those features are not part of this project.

## Setup and run

From the `NetPulse` project root, create and select a Python virtual environment in VS Code:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

On Windows, activate with `.venv\Scripts\activate` instead. Select `.venv` using VS Code's **Python: Select Interpreter** command. Open http://127.0.0.1:8000/docs for Swagger UI, or http://127.0.0.1:8000/openapi.json for the generated contract.

Uvicorn creates `netpulse.db` in the current project directory when the app starts. The database is ignored by Git; do not delete it to restart the app.

Run the isolated tests from the project root:

```bash
python -m pytest -q
```

## Swagger walkthrough

For a clean walkthrough with the exact counts below, stop Uvicorn and remove `netpulse.db` only if it contains disposable lab data. Otherwise, use fresh device IDs and adjust the expected counts. In Swagger at `/docs`, use **POST /devices** twice with these request bodies (each should return 201):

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

These are walkthrough inputs, not preloaded application data. Once registered, records remain in SQLite across server restarts.

## Retained Hands-on 2 behavior

`GET /devices/summary` reports device counts and sorted unique device types. Domain errors are mapped centrally to 409 and 404 responses, while request validation remains FastAPI's 422 response. `GET /devices/{device_id}/probe` performs a deterministic simulated asynchronous wait and does not change device status or alerts.

The probe remains simulated and does not change device status or alerts. Run the sequential-versus-concurrent wait demonstration from the project root:

```bash
python -m examples.async_probe_demo
```

## SQLite CRUD demonstration

Run the standalone CRUD example:

```bash
python -m examples.sqlite_crud_demo
```

It uses a temporary database, demonstrates Create, Read, Update, and Delete, and removes that temporary database when it exits. It does not delete data from `netpulse.db`, and the API has no public DELETE endpoint.

## Python runtime

FastAPI is the ASGI application; Uvicorn is the ASGI server that runs it. ASGI supports async endpoints such as the simulated probe. The probe route performs a short synchronous SQLAlchemy lookup before awaiting the simulated I/O wait, so that lookup briefly blocks the event loop in this small exercise. A production design should use a synchronous route for synchronous database work or an async database driver. Older WSGI interfaces are synchronous and do not provide the same native async request handling.

## Architecture

NetPulse is a modular monolith: its layers are part of one deployable application. Routes handle HTTP; the service enforces duplicate and missing-device rules and detects status transitions. The SQLAlchemy repository implements the `DeviceRepository` protocol, and each request receives one SQLAlchemy session. The session dependency commits successful requests and rolls back exceptions, so an offline status update and its alert are saved atomically.

FastAPI generates `/openapi.json` from route declarations, response codes, and Pydantic models; Swagger UI uses that schema to display the eight API endpoints, examples, and validation rules.