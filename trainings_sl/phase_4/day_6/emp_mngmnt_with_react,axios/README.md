# Employee Management API

A FastAPI and MongoDB learning project with separate route, service, repository,
and validation layers. Employee records persist in MongoDB.

## Setup

Requires Python 3.10+ and a running MongoDB server.

```sh
cd 'trainings_sl/phase_4/day_6/emp_mngmnt_with_react,axios'
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
```

By default the API uses `mongodb://127.0.0.1:27017` and database
`employee_management_day6`. Set `MONGODB_URI` and `MONGODB_DATABASE` to override
them. The API creates a unique index on `emp_id` at startup, which requires
MongoDB to be reachable and existing employee IDs to be unique. Use a separate
database if another application uses a different employee schema.

Open <http://127.0.0.1:8000/docs> for interactive API documentation.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/employees` | List employees ordered by ID |
| POST | `/api/employees` | Add an employee |
| GET | `/api/employees/{emp_id}` | Get an employee |
| PUT | `/api/employees/{emp_id}` | Replace an employee |
| DELETE | `/api/employees/{emp_id}` | Delete one employee |
| DELETE | `/api/employees` | Delete **all** employees; returns `deleted_count` |

Example request for POST or PUT:

```json
{"emp_id": 1, "ename": "Asha", "salary": 50000, "design": "Developer"}
```

IDs must be positive integers. Names and designations must contain 2–100
characters after trimming whitespace; salaries must be finite and nonnegative.
PUT requires all fields and the body ID must match the URL. Invalid data
returns 422, mismatched IDs return 400, duplicate IDs return 409, missing
employees return 404, and database operation failures return 503. Successful
creation returns 201; deleting one employee returns 204.

This learning API has no authentication. In particular, delete-all removes every
record in the configured collection. Do not expose it directly to the internet.

## Tests

```sh
.venv/bin/python -m pytest -q
```

Tests use an in-memory MongoDB mock and do not touch your database.
