# Employee Management with MongoDB

A small FastAPI and MongoDB employee directory with create, search, update, and delete operations.

## Requirements

- Python 3.10 or newer
- MongoDB running locally, or a MongoDB connection URI

## Setup

From this directory, create a virtual environment and install the requirements:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

The defaults connect to `mongodb://127.0.0.1:27017` and use the `employee_management` database. Override them when needed:

```sh
export MONGODB_URI='mongodb://127.0.0.1:27017'
export MONGODB_DATABASE='employee_management'
```

Start the API and web interface:

```sh
.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000/> for the employee directory, <http://127.0.0.1:8000/docs> for interactive API documentation, or <http://127.0.0.1:8000/api/health> to check the MongoDB connection.

The API creates a unique index on employee email when it starts. Employee records are stored in the `employees` collection. Do not expose this development server directly to the internet.

## Tests

```sh
.venv/bin/python -m pytest -q
```

Tests use a randomly named disposable database and drop it after the test session. They use the URI in `MONGODB_URI` if set, so keep that URI pointed at a development MongoDB instance when running tests.
