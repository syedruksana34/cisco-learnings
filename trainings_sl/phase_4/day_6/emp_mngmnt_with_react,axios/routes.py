from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request, Response, status

from repository import EmployeeRepository
from schemas import DeleteResult, Employee
from service import EmployeeService

router = APIRouter(prefix="/api/employees", tags=["employees"])
EmployeeId = Annotated[int, Path(gt=0)]


def get_service(request: Request) -> EmployeeService:
    return EmployeeService(EmployeeRepository(request.app.state.employees))


Service = Annotated[EmployeeService, Depends(get_service)]


@router.get("", response_model=list[Employee])
def get_all_employees(service: Service):
    return service.get_all()


@router.post("", response_model=Employee, status_code=status.HTTP_201_CREATED)
def add_employee(employee: Employee, service: Service):
    return service.add(employee)


@router.delete("", response_model=DeleteResult)
def delete_all_employees(service: Service):
    return {"deleted_count": service.delete_all()}


@router.get("/{emp_id}", response_model=Employee)
def get_employee(emp_id: EmployeeId, service: Service):
    return service.get_by_id(emp_id)


@router.put("/{emp_id}", response_model=Employee)
def update_employee(emp_id: EmployeeId, employee: Employee, service: Service):
    return service.update(emp_id, employee)


@router.delete("/{emp_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(emp_id: EmployeeId, service: Service):
    service.delete_by_id(emp_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
