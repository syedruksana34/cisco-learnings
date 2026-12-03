import os
import sqlite3
from contextlib import asynccontextmanager, closing
from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

DATABASE_PATH = Path(os.getenv("EMPLOYEE_DB_PATH", Path(__file__).with_name("employees.db")))


class EmployeeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    department: str = Field(min_length=1, max_length=100)


class Employee(EmployeeCreate):
    id: int


@asynccontextmanager
async def lifespan(app: FastAPI):
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                department TEXT NOT NULL
            )"""
        )
        connection.commit()
    yield


app = FastAPI(title="Employee Database Service", lifespan=lifespan)


@app.post("/employees", response_model=Employee, status_code=status.HTTP_201_CREATED)
def create_employee(employee: EmployeeCreate):
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        cursor = connection.execute(
            "INSERT INTO employees (name, department) VALUES (?, ?)",
            (employee.name, employee.department),
        )
        connection.commit()
        return {"id": cursor.lastrowid, **employee.model_dump()}


@app.get("/employees", response_model=list[Employee])
def list_employees():
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            "SELECT id, name, department FROM employees ORDER BY id"
        ).fetchall()
        return [dict(row) for row in rows]


@app.get("/employees/{employee_id}", response_model=Employee)
def get_employee(employee_id: int):
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            "SELECT id, name, department FROM employees WHERE id = ?", (employee_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return dict(row)
