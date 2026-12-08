# NetPulse

Hands-on 6 extends Project 5 without rebuilding the app. It preserves SQLite persistence, structured logs, request IDs, the existing API and inventory dashboard, and adds React device registration plus backend-driven search and filters. Pagination controls and status editing are not part of this lab.

## Run the application

From the project root, start the FastAPI backend in Terminal 1:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

On Windows PowerShell, activate with `\.venv\Scripts\Activate.ps1`. Swagger is at http://127.0.0.1:8000/docs.

## Device registration

`POST /devices` requires `device_id`, `name`, `device_type`, and `ip_address`; `status` is optional and defaults to `online`. `device_id` is a caller-supplied string, `device_type` must be `router`, `switch`, or `server`, and `ip_address` must be a valid IPv4 address. Successful creation returns 201, duplicate IDs return 409, and invalid fields return 422. Devices are saved to the existing SQLite database.

The React form uses this actual schema and posts to the existing endpoint. It does not generate IDs or add backend routes.

The Swagger evidence captures `RTR-110` being created with HTTP 201; submitting the same request again returns HTTP 409. `RTR-110` is already stored in this persistent verification database, so use a fresh unused ID for another successful registration check. The React walkthrough uses `RTR-106`.

In Terminal 2, start the React app:

```bash
cd frontend
npm install
npm run build
npm run dev
```

Open the Vite URL printed in the terminal, usually http://localhost:5173. The Vite `/api` proxy forwards to `http://127.0.0.1:8000`; when that port is occupied, set `VITE_API_TARGET` before `npm run dev` to the backend's actual local URL.

## Device list API

`GET /devices` keeps its JSON list response and accepts optional `status`, `device_type`, `search`, `limit` and `offset` query parameters. Filtering is case-insensitive for `search`, which checks device ID, name and IP address. Results are sorted by `device_id` before pagination.

- Without `limit` and `offset`, all matches are returned.
- `limit` accepts 1 through 100. If `offset` is provided without `limit`, the default page size is 20.
- `offset` must be zero or greater.
- Invalid pagination values return HTTP 422.

Examples:

```text
GET /devices?status=offline
GET /devices?device_type=router
GET /devices?search=Cisco
GET /devices?limit=5&offset=5
```

Search and filters can be combined, for example `GET /devices?search=Branch&status=offline&device_type=router`. A search with no matches returns an empty JSON list. Pagination remains available in the backend but there are no React pagination controls.

## Seed data

Do not delete or reset `netpulse.db`; it contains the records copied from Hands-on 4. The model requires a string `device_id`, so `scripts/seed_devices.py` assigns stable `SEED-...` IDs to the 15 specified sample devices. It checks existing IDs, names and IP addresses, inserts missing records only, and reports inserted/skipped counts.

```bash
python scripts/seed_devices.py
python scripts/seed_devices.py
```

The second run inserts zero devices and skips the 15 existing demo rows. Existing records are not overwritten. Project 6 started from the 18-device H5 database; H6 added `RTR-106` via React and `RTR-110` for the Swagger registration check. This verification copy now has 20 devices: 14 online and 6 offline. The two inherited `Branch Router` entries have different IDs and IP addresses and are preserved as distinct devices. Other databases may have different totals.

## Dashboard

The dashboard's Add Device button opens a form for the verified POST schema. It validates required fields, shows submission/loading and API error states, closes on success, then refreshes inventory and summary counts. Search, Status, and Device Type controls send their selected parameters to `GET /devices`; filtering happens in the backend. The summary cards remain based on the full inventory. Clear Filters restores all rows, with no pagination UI or status editing.

## Preserved behavior

The existing summary, probe, alerts, health, 404/409/422 handling, request-ID middleware and JSON events remain available. The probe is simulated. SQLite transactions and alert behavior are unchanged. The H4 logging redaction is a last-resort safety net; do not log request bodies, personal data or secrets.