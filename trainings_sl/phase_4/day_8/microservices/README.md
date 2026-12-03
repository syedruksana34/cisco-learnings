# FastAPI microservices with HTTPX

This example has two independently running FastAPI services and an API gateway:

1. **Database service** (port 8001) owns an SQLite database and creates and reads employees.
2. **Client service** (port 8002) uses HTTPX to fetch employees from the database service over HTTP. It does not access the database directly.
3. **API gateway** (port 8000) routes requests with `/database` and `/client` prefixes to the corresponding service.

SQLite is included with Python; no separate database server is needed. The database file is created next to `database_service.py` and persists between restarts.

## Setup

From this directory, create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

In three separate terminals, activate the environment and run:

```bash
# Terminal 1
python -m uvicorn database_service:app --host 127.0.0.1 --port 8001
```

```bash
# Terminal 2
python -m uvicorn client_service:app --host 127.0.0.1 --port 8002
```

```bash
# Terminal 3
python -m uvicorn api_gateway:app --host 127.0.0.1 --port 8000
```

All commands must be run from this directory. Open the database service's [Swagger UI](http://127.0.0.1:8001/docs) or the client service's [Swagger UI](http://127.0.0.1:8002/docs). The gateway forwards API requests; use the individual services' Swagger pages for their interactive documentation.
The [gateway root](http://127.0.0.1:8000/) lists the employee routes.

## Try it

Create an employee through the gateway, which forwards the request to the database service:

```bash
curl -X POST http://127.0.0.1:8000/database/employees \
  -H 'Content-Type: application/json' \
  -d '{"name":"Asha","department":"Engineering"}'
```

The response contains the generated ID, for example `{"name":"Asha","department":"Engineering","id":1}`. Fetch the data through the gateway and client service:

```bash
curl http://127.0.0.1:8000/client/employees
curl http://127.0.0.1:8000/client/employees/1
```

Use the returned ID instead of `1` if it differs. You can also read directly from the database service through `/database/employees`. A missing employee or unknown gateway service returns 404. If a service is unavailable, the gateway returns 503; a gateway timeout returns 504. The client service returns 503 for an unavailable database service, 504 for a timeout, and 502 for other upstream HTTP errors.

To use a different database file, set `EMPLOYEE_DB_PATH` before starting the database service. Set `DATABASE_SERVICE_URL` before starting the client service and gateway if the database service address differs. Set `CLIENT_SERVICE_URL` before starting the gateway if the client service address differs.

## React frontend

With all three Python services running, open a fourth terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the URL printed by Vite (normally http://127.0.0.1:5173). The frontend creates employees through the gateway's database route and lists or looks them up through its client route. Vite proxies `/api` requests to the gateway, so no browser CORS configuration is needed. If the gateway uses another address, start Vite with `GATEWAY_URL=http://127.0.0.1:8000 npm run dev`, replacing the URL as needed.

Run `npm run build` to build the frontend. The Vite proxy is for development only; serving the production build requires a web server configured to forward `/api` to the gateway while removing the `/api` prefix.

Run the focused tests with `python -m pytest -q`. This is a local learning example: the gateway buffers request and response bodies, does not proxy WebSockets, and has no authentication or rate limiting. It is not intended for direct production exposure.
