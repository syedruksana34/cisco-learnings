import json

from django.test import SimpleTestCase

from employee_api.views import employees


class EmployeeAPITests(SimpleTestCase):
    def setUp(self):
        employees.clear()

    def test_frontend_is_served(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Employee directory", b"".join(response.streaming_content))

    def test_get_empty_list_and_create_employee(self):
        self.assertEqual(self.client.get("/api/employees/").json(), [])
        employee = {"id": 1, "name": "Asha", "age": 26, "salary": 50000, "desig": "Developer"}
        response = self.client.post("/api/employees/", data=json.dumps(employee), content_type="application/json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json(), employee)
        self.assertEqual(self.client.get("/api/employees/").json(), [employee])

    def test_duplicate_id(self):
        employee = {"id": 1, "name": "Asha", "age": 26, "salary": 50000, "desig": "Developer"}
        self.client.post("/api/employees/", data=json.dumps(employee), content_type="application/json")
        response = self.client.post("/api/employees/", data=json.dumps(employee), content_type="application/json")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(len(employees), 1)

    def test_invalid_input_and_method(self):
        self.assertEqual(self.client.post("/api/employees/", data="{", content_type="application/json").status_code, 400)
        self.assertEqual(self.client.post("/api/employees/", data="[]", content_type="application/json").status_code, 400)
        employee = {"id": True, "name": "Asha", "age": 26, "salary": 50000, "desig": "Developer"}
        self.assertEqual(self.client.post("/api/employees/", data=json.dumps(employee), content_type="application/json").status_code, 400)
        self.assertEqual(self.client.delete("/api/employees/").status_code, 405)

    def test_swagger_documentation(self):
        response = self.client.get("/docs/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'url: "/openapi.json"')
        schema = self.client.get("/openapi.json").json()
        self.assertEqual(set(schema["paths"]["/api/employees/"]), {"get", "post"})
        self.assertEqual(set(schema["components"]["schemas"]["Employee"]["required"]), {"id", "name", "age", "salary", "desig"})
        self.assertIn("201", schema["paths"]["/api/employees/"]["post"]["responses"])
        self.assertEqual(set(schema["paths"]["/api/employees/{employee_id}/"]) - {"parameters"}, {"get", "put", "delete"})

    def test_get_update_and_delete_employee(self):
        employee = {"id": 1, "name": "Asha", "age": 26, "salary": 50000, "desig": "Developer"}
        self.client.post("/api/employees/", data=json.dumps(employee), content_type="application/json")
        self.assertEqual(self.client.get("/api/employees/1/").json(), employee)

        updated = {**employee, "salary": 60000, "desig": "Senior Developer"}
        response = self.client.put("/api/employees/1/", data=json.dumps(updated), content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), updated)
        self.assertEqual(self.client.get("/api/employees/").json(), [updated])

        self.assertEqual(self.client.delete("/api/employees/1/").status_code, 204)
        self.assertEqual(self.client.get("/api/employees/1/").status_code, 404)
        self.assertEqual(self.client.get("/api/employees/").json(), [])

    def test_detail_errors_do_not_change_employee(self):
        employee = {"id": 1, "name": "Asha", "age": 26, "salary": 50000, "desig": "Developer"}
        self.client.post("/api/employees/", data=json.dumps(employee), content_type="application/json")
        self.assertEqual(self.client.get("/api/employees/99/").status_code, 404)
        self.assertEqual(self.client.delete("/api/employees/99/").status_code, 404)
        self.assertEqual(self.client.put("/api/employees/99/", data=json.dumps(employee), content_type="application/json").status_code, 404)
        self.assertEqual(self.client.put("/api/employees/1/", data="{", content_type="application/json").status_code, 400)
        self.assertEqual(self.client.put("/api/employees/1/", data=json.dumps({**employee, "id": 2}), content_type="application/json").status_code, 400)
        self.assertEqual(self.client.put("/api/employees/1/", data=json.dumps({**employee, "salary": -1}), content_type="application/json").status_code, 400)
        self.assertEqual(self.client.get("/api/employees/1/").json(), employee)