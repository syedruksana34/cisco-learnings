import json
import math
from pathlib import Path
from threading import Lock

from django.http import FileResponse, HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

employees = []
employees_lock = Lock()


@require_http_methods(["GET"])
def home(request):
    return FileResponse((Path(__file__).resolve().parent / "index.html").open("rb"), content_type="text/html; charset=utf-8")


@require_http_methods(["GET"])
def openapi_schema(request):
    employee_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["id", "name", "age", "salary", "desig"],
        "properties": {
            "id": {"type": "integer", "minimum": 1, "example": 2},
            "name": {"type": "string", "pattern": "\\S", "example": "Ravi"},
            "age": {"type": "integer", "minimum": 1, "example": 25},
            "salary": {"type": "number", "minimum": 0, "example": 50000},
            "desig": {"type": "string", "pattern": "\\S", "example": "Developer"},
        },
    }
    employee = {"$ref": "#/components/schemas/Employee"}
    return JsonResponse({
        "openapi": "3.0.3",
        "info": {"title": "Employee API", "version": "1.0.0"},
        "paths": {
            "/api/employees/": {
                "get": {
                    "summary": "List employees",
                    "responses": {
                        "200": {
                            "description": "Employee list",
                            "content": {"application/json": {"schema": {"type": "array", "items": employee}}},
                        },
                    },
                },
                "post": {
                    "summary": "Add an employee",
                    "requestBody": {
                        "required": True,
                        "content": {"application/json": {"schema": employee}},
                    },
                    "responses": {
                        "201": {"description": "Employee created", "content": {"application/json": {"schema": employee}}},
                        "400": {"description": "Invalid employee details"},
                        "409": {"description": "Employee ID already exists"},
                    },
                },
            },
            "/api/employees/{employee_id}/": {
                "parameters": [{
                    "name": "employee_id", "in": "path", "required": True,
                    "schema": {"type": "integer", "minimum": 1},
                }],
                "get": {
                    "summary": "Get an employee",
                    "responses": {
                        "200": {"description": "Employee found", "content": {"application/json": {"schema": employee}}},
                        "404": {"description": "Employee not found"},
                    },
                },
                "put": {
                    "summary": "Update an employee",
                    "description": "Provide all fields; id must match the path.",
                    "requestBody": {"required": True, "content": {"application/json": {"schema": employee}}},
                    "responses": {
                        "200": {"description": "Employee updated", "content": {"application/json": {"schema": employee}}},
                        "400": {"description": "Invalid employee details or mismatched ID"},
                        "404": {"description": "Employee not found"},
                    },
                },
                "delete": {
                    "summary": "Delete an employee",
                    "responses": {"204": {"description": "Employee deleted"}, "404": {"description": "Employee not found"}},
                },
            },
        },
        "components": {"schemas": {"Employee": employee_schema}},
    })


@require_http_methods(["GET"])
def swagger_ui(request):
    return HttpResponse("""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Employee API Documentation</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.18.2/swagger-ui.css">
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.18.2/swagger-ui-bundle.js"></script>
  <script>SwaggerUIBundle({url: "/openapi.json", dom_id: "#swagger-ui"});</script>
</body>
</html>""")


def parse_employee(request):
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError("Invalid JSON body")

    if not isinstance(data, dict) or set(data) != {"id", "name", "age", "salary", "desig"}:
        raise ValueError("Provide id, name, age, salary, and desig")

    employee_id = data["id"]
    age = data["age"]
    salary = data["salary"]
    name = data["name"]
    desig = data["desig"]
    if (
        type(employee_id) is not int or employee_id <= 0
        or type(age) is not int or age <= 0
        or type(salary) not in (int, float) or (isinstance(salary, float) and not math.isfinite(salary)) or salary < 0
        or not isinstance(name, str) or not name.strip()
        or not isinstance(desig, str) or not desig.strip()
    ):
        raise ValueError("Invalid employee details")

    return {"id": employee_id, "name": name.strip(), "age": age, "salary": salary, "desig": desig.strip()}


@csrf_exempt
@require_http_methods(["GET", "POST"])
def employee_collection(request):
    if request.method == "GET":
        with employees_lock:
            return JsonResponse(list(employees), safe=False)

    try:
        employee = parse_employee(request)
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    with employees_lock:
        if any(existing["id"] == employee["id"] for existing in employees):
            return JsonResponse({"error": "Employee ID already exists"}, status=409)
        employees.append(employee)
    return JsonResponse(employee, status=201)


@csrf_exempt
@require_http_methods(["GET", "PUT", "DELETE"])
def employee_detail(request, employee_id):
    with employees_lock:
        index = next((index for index, employee in enumerate(employees) if employee["id"] == employee_id), None)
        if index is None:
            return JsonResponse({"error": "Employee not found"}, status=404)
        if request.method == "GET":
            return JsonResponse(employees[index])
        if request.method == "DELETE":
            employees.pop(index)
            return HttpResponse(status=204)
        try:
            employee = parse_employee(request)
        except ValueError as exc:
            return JsonResponse({"error": str(exc)}, status=400)
        if employee["id"] != employee_id:
            return JsonResponse({"error": "Employee ID must match the URL"}, status=400)
        employees[index] = employee
        return JsonResponse(employee)