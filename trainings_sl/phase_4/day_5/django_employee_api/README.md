# Django Employee API

A simple local Django API that stores employees in a Python list. Data is lost when the server restarts and is not shared between processes. This is a learning demo, not a production service: it has no authentication and does not enforce CSRF protection.

## Setup and run

Install the requirements in your preferred Python environment, then run:

```sh
python -m pip install -r requirements.txt
python manage.py runserver 127.0.0.1:8002 --noreload
```

Run the commands from this project directory. No database or migrations are required.

Open <http://127.0.0.1:8002/> for the employee directory, or <http://127.0.0.1:8002/docs/> for Swagger UI. In Swagger, expand an endpoint, select **Try it out**, and click **Execute**. The Swagger UI files load from a CDN and require an internet connection; the directory and API work locally.

## Endpoints

```sh
curl http://127.0.0.1:8002/api/employees/

curl -X POST http://127.0.0.1:8002/api/employees/ \
  -H 'Content-Type: application/json' \
  -d '{"id": 1, "name": "Asha", "age": 26, "salary": 50000, "desig": "Developer"}'

curl http://127.0.0.1:8002/api/employees/1/

curl -X PUT http://127.0.0.1:8002/api/employees/1/ \
  -H 'Content-Type: application/json' \
  -d '{"id": 1, "name": "Asha", "age": 26, "salary": 60000, "desig": "Senior Developer"}'

curl -X DELETE http://127.0.0.1:8002/api/employees/1/
```

GET returns a JSON array. POST returns the new employee with status 201, invalid input with 400, or a duplicate ID with 409. IDs and ages must be positive integers, salary must be a nonnegative finite number, and name and designation must be nonempty strings.

GET by ID returns one employee. PUT replaces all fields and requires the body ID to match the URL. DELETE returns 204. A missing employee returns 404.

## Tests

```sh
python manage.py test employee_api
```