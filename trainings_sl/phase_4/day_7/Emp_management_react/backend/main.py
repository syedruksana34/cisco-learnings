
from typing import Literal

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field, field_validator
from database import employee_collection

app = FastAPI(title="Employee Management System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class EmployeeData(BaseModel):
    full_name: str
    email: EmailStr
    designation: str
    salary: float = Field(ge=0, allow_inf_nan=False)

    @field_validator("full_name", "designation")
    @classmethod
    def validate_non_blank_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Field must not be blank")
        return value


class Employee(EmployeeData):
    designation: Literal[
        "Manager",
        "Software Engineer",
        "Senior Software Engineer",
        "HR Executive",
        "Accountant",
        "Other",
    ]


class EmployeeUpdate(EmployeeData):
    pass


@app.get("/")
def home():
    return {"message": "Welcome to Employee Management System"}


# ADD EMPLOYEE
@app.post("/employees")
def add_employee(employee: Employee):

    if employee_collection.find_one({"email": employee.email}):
        raise HTTPException(
            status_code=400,
            detail="Employee email already exists"
        )

    result = employee_collection.insert_one(
        employee.model_dump()
    )

    return {
        "message": "Employee added successfully",
        "id": str(result.inserted_id)
    }


# GET ALL EMPLOYEES
@app.get("/employees")
def get_employees():

    employees = list(employee_collection.find())

    for emp in employees:
        emp["_id"] = str(emp["_id"])

    return employees


@app.put("/employees/{employee_id}")
def update_employee(employee_id: str, employee: EmployeeUpdate):
    try:
        object_id = ObjectId(employee_id)
    except InvalidId as error:
        raise HTTPException(
            status_code=400,
            detail="Invalid employee ID"
        ) from error

    if not employee_collection.find_one({"_id": object_id}):
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    existing_employee = employee_collection.find_one({
        "_id": {"$ne": object_id},
        "email": employee.email
    })
    if existing_employee:
        raise HTTPException(
            status_code=400,
            detail="Employee email already exists"
        )

    result = employee_collection.update_one(
        {"_id": object_id},
        {"$set": employee.model_dump()}
    )
    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    return {"message": "Employee updated successfully"}


@app.delete("/employees/{employee_id}")
def delete_employee(employee_id: str):
    try:
        object_id = ObjectId(employee_id)
    except InvalidId as error:
        raise HTTPException(
            status_code=400,
            detail="Invalid employee ID"
        ) from error

    result = employee_collection.delete_one({"_id": object_id})
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    return {"message": "Employee deleted successfully"}
