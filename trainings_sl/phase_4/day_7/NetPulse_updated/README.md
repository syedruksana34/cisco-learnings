# NetPulse

NetPulse is a small modular FastAPI network-device monitoring API. It stores devices and offline-transition alerts in a local SQLite database at `netpulse.db` in the project working directory. Data persists when the server restarts. The simulated probe does not contact devices.

Activate the project's existing virtual environment and install the dependencies, then run these commands from this directory:

```bash
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
python -m pytest -q
```

Open http://127.0.0.1:8000/docs for the API documentation.

`GET /devices` returns a JSON list sorted by device ID. Optional `status` and
`device_type` parameters filter exact values; `search` matches the name, ID, or
IP address without case sensitivity. `limit` accepts 1–100 and `offset` accepts
zero or more. Without either parameter all matches are returned; an offset
without a limit uses the default page size of 50.

To insert the 15 Hands-on 5 demo devices, run from this directory:

```bash
python scripts/seed_devices.py
```

The script uses the same `netpulse.db` as the API, creates it if necessary, and
reports inserted and skipped counts. It skips any demo row whose name or IP
address already exists, leaving existing records unchanged. New IDs are UUIDs.
Running the script again skips the existing demo records.

Run the React dashboard in a second terminal:

```bash
cd frontend
npm install
npm run build
npm run dev
```

Open the Vite URL shown in the terminal (normally http://localhost:5173).
Vite proxies `/devices` to the FastAPI server at http://127.0.0.1:8000.

The dashboard's **Add Device** form uses `POST /devices` with `device_id`,
`name`, `device_type` (`router`, `switch`, or `server`), and `ip_address`.
The backend validates the IPv4 address, returns `201` when registration
succeeds, and `409` if the device ID already exists. Omitted status defaults
to `online`.

Search and the status/type selectors send `search`, `status`, and
`device_type` query parameters to `GET /devices`. The summary cards continue
to count the full inventory while the table shows matching results. **Clear
filters** resets the table to all devices.

Run the isolated CRUD demonstration with `python -m examples.sqlite_crud_demo`. It creates a temporary SQLite database, demonstrates Create, Read, Update, and Delete, and removes that database when it exits. It does not modify `netpulse.db` or add a public DELETE endpoint.

FastAPI generates `/openapi.json` from the declared routes, request and response models, status codes, and documentation metadata. Swagger UI at `/docs` reads that schema to display the interactive API reference.

The routes handle HTTP requests and translate service errors to HTTP responses. The service applies registration and status-transition rules. The repository owns database reads and writes, and the event function records an alert when an existing device first changes from online to offline. The request-scoped SQLAlchemy session commits once after a successful request and rolls back if an exception occurs, so the status change and its alert are atomic.

`GET /analytics/devices` is a read-only summary of device totals, online/offline
counts by type, alert counts for every device (including zero-alert devices),
devices with multiple alerts, and the latest alert per device (up to 10,
ordered newest first). It uses grouped counts, inner and outer joins, `HAVING`,
and a ranked latest-alert subquery. The `alerts(device_id, timestamp)` index
supports these joins and per-device time ordering; startup creates it for an
existing database as well as a new one.

To safely demonstrate repeat alerts on the seeded core and branch routers, run
from the project directory:

```bash
python scripts/seed_demo_alerts.py
python scripts/seed_demo_alerts.py
```

Each run first makes and integrity-checks a timestamped backup under
`backups/`. The first run inserts missing demo rows; the second skips them.
Demo messages have stable `[DEMO H7]` keys, and the core router has two alerts
so it appears in the repeated-alert results. To remove only those exact demo
rows, run `python scripts/cleanup_demo_alerts.py`; it also backs up the
database first. The scripts do not change devices or unrelated alerts.

Uvicorn is the ASGI server that runs the FastAPI ASGI application. ASGI supports asynchronous endpoints such as the simulated probe. The database routes use synchronous SQLAlchemy sessions and synchronous route handlers, allowing FastAPI to run those database operations in its thread pool rather than blocking the async event loop. This differs from the older synchronous WSGI interface, which does not provide ASGI's native async request model.

Application events are appended as one JSON object per line to `logs/netpulse.jsonl`; Uvicorn startup and access messages remain plain text in the server terminal. The request ID correlates events from one HTTP request, while the device ID identifies the affected network device. INFO records successful workflow events, WARNING records handled 404/409 domain errors, and ERROR records unexpected failures with a stack trace that omits exception messages. The log rotates at 5 MB and retains three backups.

Do not log request bodies, credentials, personal data, or whole exception messages. A final redaction processor masks exact top-level fields named `password`, `token`, `api_key`, `authorization`, and `secret` (case-insensitive); it is only a safety net and does not inspect nested objects. Clients may supply a 1-64 character request ID using letters, numbers, `_`, or `-`; invalid values are replaced with a generated ID.