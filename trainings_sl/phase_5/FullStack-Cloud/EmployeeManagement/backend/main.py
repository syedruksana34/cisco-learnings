
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from mysql.connector.errors import IntegrityError

from database import get_connection

load_dotenv()

app = FastAPI(title="Employee Management")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv(
        "CORS_ORIGINS", "http://localhost:5173"
    ).split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


# Employee Model
class Employee(BaseModel):
    name: str
    age: int
    department: str
    salary: float


# Home API
@app.get("/")
def home():
    return {"message": "FastAPI is running with TiDB Cloud"}


# Test Database Connection
@app.get("/test-db")
def test_database():
    db = get_connection()
    db.close()

    return {"message": "TiDB Cloud connected successfully"}


# 1. GET ALL EMPLOYEES
@app.get("/employees")
def get_employees():
    db = get_connection()
    cursor = db.cursor(dictionary=True)

    try:
        cursor.execute("SELECT * FROM employees")
        return cursor.fetchall()

    finally:
        cursor.close()
        db.close()


# 2. GET EMPLOYEE BY ID
@app.get("/employees/{id}")
def get_employee(id: int):
    db = get_connection()
    cursor = db.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM employees WHERE id = %s",
            (id,)
        )

        employee = cursor.fetchone()

        if employee is None:
            raise HTTPException(
                status_code=404,
                detail="Employee not found"
            )

        return employee

    finally:
        cursor.close()
        db.close()


# 3. ADD EMPLOYEE
@app.post("/employees", status_code=201)
def add_employee(employee: Employee):
    db = get_connection()
    cursor = db.cursor()

    try:
        query = """
            INSERT INTO employees
            (name, age, department, salary)
            VALUES (%s, %s, %s, %s)
        """

        values = (
            employee.name,
            employee.age,
            employee.department,
            employee.salary
        )

        cursor.execute(query, values)
        db.commit()

        return {
            "message": "Employee added successfully",
            "id": cursor.lastrowid
        }

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Employee already exists"
        )

    finally:
        cursor.close()
        db.close()


# 4. UPDATE EMPLOYEE
@app.put("/employees/{id}")
def update_employee(id: int, employee: Employee):
    db = get_connection()
    cursor = db.cursor()

    try:
        cursor.execute(
            "SELECT id FROM employees WHERE id = %s",
            (id,)
        )

        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Employee not found"
            )

        query = """
            UPDATE employees
            SET name = %s,
                age = %s,
                department = %s,
                salary = %s
            WHERE id = %s
        """

        values = (
            employee.name,
            employee.age,
            employee.department,
            employee.salary,
            id
        )

        cursor.execute(query, values)
        db.commit()

        return {"message": "Employee updated successfully"}

    finally:
        cursor.close()
        db.close()


# 5. DELETE EMPLOYEE BY ID
@app.delete("/employees/{id}")
def delete_employee(id: int):
    db = get_connection()
    cursor = db.cursor()

    try:
        cursor.execute(
            "DELETE FROM employees WHERE id = %s",
            (id,)
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Employee not found"
            )

        db.commit()

        return {"message": "Employee deleted successfully"}

    finally:
        cursor.close()
        db.close()


# 6. DELETE ALL EMPLOYEES
@app.delete("/employees")
def delete_all_employees():
    db = get_connection()
    cursor = db.cursor()

    try:
        cursor.execute("DELETE FROM employees")

        count = cursor.rowcount
        db.commit()

        return {
            "message": "All employees deleted successfully",
            "deleted_count": count
        }

    finally:
        cursor.close()
        db.close()
