# NetPulse

A small device-monitoring API for an architecture exercise. It does not ping real devices. Devices and alerts are stored in the local SQLite database `netpulse.db` and survive application restarts. Application logs are structured JSON and each HTTP request has a correlation ID.

## Capstone progression

Hands-on 4 extends `netpulse_project_3` from Hands-on 3 rather than rebuilding it. It preserves the existing API, SQLite persistence, repository contract, transaction boundary and business rules, then adds structured JSON logs, request-ID tracing and sensitive-field redaction. No new public API endpoints or database are introduced.

## Setup and run

From the `NetPulse` project root, create and select a Python virtual environment in VS Code:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

On Windows, activate with `.venv\Scripts\activate` instead. Select `.venv` using VS Code's **Python: Select Interpreter** command. Open http://127.0.0.1:8000/docs for Swagger UI, or http://127.0.0.1:8000/openapi.json for the generated contract.

Uvicorn creates `netpulse.db` in the current project directory when the app starts. The database is ignored by Git; do not delete it to restart the app.

Run the isolated tests from the project root:

```bash
python -m pytest -q
```

## Swagger walkthrough

Do not delete `netpulse.db`; it contains Hands-on 3 data. Use fresh IDs for this walkthrough. In Swagger at `/docs`, use **POST /devices** with this body (expect 201):

```json
{
  "device_id": "RTR-401",
  "name": "Branch Router",
  "device_type": "router",
  "ip_address": "192.168.10.41",
  "status": "online"
}
```

`GET /devices/RTR-401` reads the saved record. To trace the offline transition, send the PATCH from a terminal with `X-Request-ID: lab-trace-401`:

```bash
curl -i -X PATCH "http://127.0.0.1:8000/devices/RTR-401/status" \
  -H "Content-Type: application/json" \
  -H "X-Request-ID: lab-trace-401" \
  -d '{"status":"offline"}'
```

The response includes the same `X-Request-ID`. `GET /alerts` should show one alert for `RTR-401`; repeating the PATCH must not create another alert. The device summary and simulated probe retain their Hands-on 2 behavior.

These are walkthrough inputs, not preloaded data. The copied SQLite records remain intact, and new records persist across server restarts.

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

## Structured logging and tracing

NetPulse configures Python logging once at startup. Application events use JSON with an `event`, `level` and ISO-8601 `timestamp`; request-scoped events also include `request_id`. Uvicorn startup and access messages remain plain text. For example:

```json
{"event":"device_status_changed","device_id":"RTR-401","previous_status":"online","status":"offline","request_id":"lab-trace-401","level":"info","timestamp":"2026-12-07T12:00:00Z"}
```

`request_id` identifies one HTTP request and correlates its route, service, alert and completion events. `device_id` identifies the device record; it may appear in several different requests. Safe client request IDs contain 1-64 ASCII letters, digits, underscores or hyphens; invalid or missing IDs are replaced with a generated ID and are never logged.

INFO records successful registration, status changes, created alerts and request completion. WARNING records handled 404/409 domain errors. ERROR records unexpected exception type and stack frames. Completion records include method, path template, status code and duration in milliseconds; query strings and request bodies are not logged.

The last-resort redaction processor masks exact case-insensitive field names `password`, `token`, `api_key`, `authorization` and `secret`, including nested fields. Developers must still avoid logging request bodies, personal data and secrets; redaction does not make unsafe logging acceptable.

## Python runtime

FastAPI is the ASGI application; Uvicorn is the ASGI server that runs it. ASGI supports async endpoints such as the simulated probe. The probe route performs a short synchronous SQLAlchemy lookup before awaiting the simulated I/O wait, so that lookup briefly blocks the event loop in this small exercise. A production design should use a synchronous route for synchronous database work or an async database driver. Older WSGI interfaces are synchronous and do not provide the same native async request handling.

## Architecture

NetPulse is a modular monolith: its layers are part of one deployable application. Routes handle HTTP; the service enforces duplicate and missing-device rules and detects status transitions. The SQLAlchemy repository implements the `DeviceRepository` protocol, and each request receives one SQLAlchemy session. The session dependency commits successful requests and rolls back exceptions, so an offline status update and its alert are saved atomically.

FastAPI generates `/openapi.json` from route declarations, response codes, and Pydantic models; Swagger UI uses that schema to display the eight API endpoints, examples, and validation rules.