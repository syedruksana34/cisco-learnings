from pymongo.errors import DuplicateKeyError

from exceptions import EmployeeAlreadyExists, EmployeeIdMismatch, EmployeeNotFound
from repository import EmployeeRepository
from schemas import Employee


class EmployeeService:
    def __init__(self, repository: EmployeeRepository):
        self.repository = repository

    def get_all(self):
        return self.repository.get_all()

    def get_by_id(self, emp_id: int):
        employee = self.repository.get_by_id(emp_id)
        if employee is None:
            raise EmployeeNotFound()
        return employee

    def add(self, employee: Employee):
        try:
            return self.repository.add(employee.model_dump())
        except DuplicateKeyError as exc:
            raise EmployeeAlreadyExists() from exc

    def update(self, emp_id: int, employee: Employee):
        if emp_id != employee.emp_id:
            raise EmployeeIdMismatch()
        updated = self.repository.update(emp_id, employee.model_dump())
        if updated is None:
            raise EmployeeNotFound()
        return updated

    def delete_by_id(self, emp_id: int):
        if not self.repository.delete_by_id(emp_id):
            raise EmployeeNotFound()

    def delete_all(self):
        return self.repository.delete_all()
