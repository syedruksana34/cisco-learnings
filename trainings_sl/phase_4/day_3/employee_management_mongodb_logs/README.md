# Employee Management with MongoDB and File Logging

A small FastAPI employee directory with MongoDB CRUD, search, validation, and an audit log stored in a separate file named `logs`.

## Requirements

- Python 3.10 or newer
- MongoDB running locally, or a MongoDB connection URI

## Setup

From this directory, create a virtual environment and install dependencies:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

The defaults connect to `mongodb://127.0.0.1:27017` and use the separate `employee_management_logs` database. Override them if required:

```sh
export MONGODB_URI='mongodb://127.0.0.1:27017'
export MONGODB_DATABASE='employee_management_logs'
```

Run the app:

```sh
.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8001
```

Open <http://127.0.0.1:8001/> for the directory, <http://127.0.0.1:8001/docs> for API documentation, or <http://127.0.0.1:8001/api/health> to check MongoDB.

## Log file

The app writes operational events to the file `logs` in this project directory. It records startup/shutdown, employee operation names, MongoDB errors, and generated record IDs. It does not write employee names, emails, salaries, request bodies, or MongoDB connection strings. The file is excluded from Git.

## Tests

```sh
.venv/bin/python -m pytest -q
```

Tests use a randomly named disposable database. Keep `MONGODB_URI` pointed to a development MongoDB instance when running them.
