# NetPulse

Hands-on 5 extends the existing Hands-on 4 NetPulse application. It keeps SQLite persistence, structured logs, request IDs, the existing API paths and business rules, and adds optional device-list queries, a safe repeatable demo seed, and a React inventory dashboard. The completed H4 folder had no `frontend/` directory, so this project adds the minimal Vite app needed for the dashboard while preserving the copied backend and database.

## Run the application

From the project root, start the FastAPI backend in Terminal 1:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

On Windows PowerShell, activate with `\.venv\Scripts\Activate.ps1`. Swagger is at http://127.0.0.1:8000/docs.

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

## Seed data

Do not delete or reset `netpulse.db`; it contains the records copied from Hands-on 4. The model requires a string `device_id`, so `scripts/seed_devices.py` assigns stable `SEED-...` IDs to the 15 specified sample devices. It checks existing IDs, names and IP addresses, inserts missing records only, and reports inserted/skipped counts.

```bash
python scripts/seed_devices.py
python scripts/seed_devices.py
```

The second run inserts zero devices and skips the 15 existing demo rows. Existing records are not overwritten. If the copied H4 database has the three records used in its walkthrough, the dashboard displays 18 devices: 12 online and 6 offline.

## Dashboard

The React app fetches `/api/devices` on load and derives Total, Online and Offline counts from the returned rows. The inventory table displays device ID, name, type, IP address and status. Device IDs are treated as strings, including UUID-style values. Loading, error and empty states are provided. Search/filter controls are intentionally not included at this level, and the dashboard contains no hardcoded device data.

## Preserved behavior

The existing summary, probe, alerts, health, 404/409/422 handling, request-ID middleware and JSON events remain available. The probe is simulated. SQLite transactions and alert behavior are unchanged. The H4 logging redaction is a last-resort safety net; do not log request bodies, personal data or secrets.