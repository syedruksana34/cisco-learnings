# NetPulse

A small device-monitoring API for an architecture exercise. It does not ping devices or persist data; all devices and alerts disappear when the application process restarts.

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

For a clean walkthrough, restart the server after editing the code. Under `POST /devices`, select **Try it out**, enter this body, and execute (expect 201):

```json
{
  "device_id": "RTR-101",
  "name": "Branch Router",
  "device_type": "router",
  "ip_address": "192.168.10.1",
  "status": "online"
}
```

Under `PATCH /devices/{device_id}/status`, enter `RTR-101` as the path parameter and `{"status": "offline"}` as the body; execute twice (expect 200 each time). `GET /alerts` then returns exactly one alert. Registering `RTR-101` again returns 409. If that ID already exists, restart the server or use `RTR-102`.

## Architecture

NetPulse is a modular monolith: its layers are part of one deployable application. Routes handle HTTP and translate service errors to 404 or 409. The service enforces duplicate and missing-device rules and detects status transitions. The repository owns the in-memory data and returns copies. The event function records an alert through the repository for each online-to-offline transition. A future database repository can implement the same methods and be injected into the service without changing its business rules.

FastAPI generates `/openapi.json` from route declarations, response codes, and Pydantic models; Swagger UI uses that schema to display the six endpoints, examples, and validation rules.