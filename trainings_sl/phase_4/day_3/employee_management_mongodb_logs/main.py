import logging
import os
import re
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from bson import ObjectId
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator
from pymongo import ASCENDING, MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
LOG_FILE = BASE_DIR / "logs"
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017")
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "employee_management_logs")

logger = logging.getLogger("employee_management")
logger.setLevel(logging.INFO)
logger.propagate = False
if not any(isinstance(handler, logging.FileHandler) for handler in logger.handlers):
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(file_handler)

mongo_client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000, tz_aware=True)
database = mongo_client[MONGODB_DATABASE]
employees = database["employees"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    mongo_client.admin.command("ping")
    employees.create_index([("email", ASCENDING)], unique=True, name="unique_employee_email")
    logger.info("application_started database=%s", MONGODB_DATABASE)
    yield
    logger.info("application_stopped database=%s", MONGODB_DATABASE)


app = FastAPI(title="Employee Management with MongoDB and File Logging", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class EmployeeInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    full_name: str = Field(min_length=2, max_length=100)
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    department: str = Field(min_length=2, max_length=80)
    job_title: str = Field(min_length=2, max_length=100)
    salary: float = Field(ge=0, allow_inf_nan=False)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower() if isinstance(value, str) else value


def serialize_employee(document: dict) -> dict:
    return {
        "id": str(document["_id"]),
        "full_name": document["full_name"],
        "email": document["email"],
        "department": document["department"],
        "job_title": document["job_title"],
        "salary": document["salary"],
        "created_at": document["created_at"].isoformat(),
        "updated_at": document["updated_at"].isoformat(),
    }


def employee_object_id(employee_id: str) -> ObjectId:
    if not ObjectId.is_valid(employee_id):
        raise HTTPException(status_code=404, detail="Employee not found")
    return ObjectId(employee_id)


@app.exception_handler(PyMongoError)
async def database_error_handler(request: Request, exc: PyMongoError):
    logger.error("mongodb_error method=%s path=%s", request.method, request.url.path)
    return JSONResponse(status_code=503, content={"detail": "MongoDB is unavailable"})


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health():
    mongo_client.admin.command("ping")
    return {"status": "ok", "database": MONGODB_DATABASE}


@app.get("/api/employees")
def list_employees(q: str | None = Query(default=None, max_length=100)):
    query = {}
    if q and q.strip():
        pattern = re.escape(q.strip())
        query = {
            "$or": [
                {"full_name": {"$regex": pattern, "$options": "i"}},
                {"email": {"$regex": pattern, "$options": "i"}},
                {"department": {"$regex": pattern, "$options": "i"}},
                {"job_title": {"$regex": pattern, "$options": "i"}},
            ]
        }
    result = [serialize_employee(item) for item in employees.find(query).sort("full_name", ASCENDING)]
    logger.info("employees_listed count=%s", len(result))
    return result


@app.post("/api/employees", status_code=201)
def create_employee(payload: EmployeeInput):
    now = datetime.now(timezone.utc)
    document = {**payload.model_dump(), "created_at": now, "updated_at": now}
    try:
        result = employees.insert_one(document)
    except DuplicateKeyError as exc:
        logger.warning("employee_create_conflict")
        raise HTTPException(status_code=409, detail="An employee with this email already exists") from exc
    employee_id = str(result.inserted_id)
    logger.info("employee_created id=%s", employee_id)
    return serialize_employee(employees.find_one({"_id": result.inserted_id}))


@app.get("/api/employees/{employee_id}")
def get_employee(employee_id: str):
    document = employees.find_one({"_id": employee_object_id(employee_id)})
    if document is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    logger.info("employee_read id=%s", employee_id)
    return serialize_employee(document)


@app.put("/api/employees/{employee_id}")
def update_employee(employee_id: str, payload: EmployeeInput):
    object_id = employee_object_id(employee_id)
    values = {**payload.model_dump(), "updated_at": datetime.now(timezone.utc)}
    try:
        result = employees.update_one({"_id": object_id}, {"$set": values})
    except DuplicateKeyError as exc:
        logger.warning("employee_update_conflict id=%s", employee_id)
        raise HTTPException(status_code=409, detail="An employee with this email already exists") from exc
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Employee not found")
    logger.info("employee_updated id=%s", employee_id)
    return serialize_employee(employees.find_one({"_id": object_id}))


@app.delete("/api/employees/{employee_id}", status_code=204)
def delete_employee(employee_id: str):
    result = employees.delete_one({"_id": employee_object_id(employee_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Employee not found")
    logger.info("employee_deleted id=%s", employee_id)
    return None
