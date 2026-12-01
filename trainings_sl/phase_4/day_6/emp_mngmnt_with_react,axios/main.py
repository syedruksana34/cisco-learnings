import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pymongo import ASCENDING, MongoClient
from pymongo.errors import PyMongoError

from exceptions import EmployeeAlreadyExists, EmployeeIdMismatch, EmployeeNotFound
from routes import router

logger = logging.getLogger(__name__)


def create_app(collection=None):
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        client = None
        try:
            if collection is None:
                client = MongoClient(
                    os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017"),
                    serverSelectionTimeoutMS=3000,
                )
                database = client[os.getenv("MONGODB_DATABASE", "employee_management_day6")]
                app.state.employees = database["employees"]
            else:
                app.state.employees = collection
            app.state.employees.create_index(
                [("emp_id", ASCENDING)], unique=True, name="unique_emp_id"
            )
            yield
        finally:
            if client is not None:
                client.close()

    app = FastAPI(title="Employee Management API", lifespan=lifespan)
    app.include_router(router)

    @app.exception_handler(EmployeeNotFound)
    async def not_found_handler(request: Request, exc: EmployeeNotFound):
        return JSONResponse(status_code=404, content={"detail": "Employee not found"})

    @app.exception_handler(EmployeeAlreadyExists)
    async def duplicate_handler(request: Request, exc: EmployeeAlreadyExists):
        return JSONResponse(status_code=409, content={"detail": "Employee ID already exists"})

    @app.exception_handler(EmployeeIdMismatch)
    async def mismatch_handler(request: Request, exc: EmployeeIdMismatch):
        return JSONResponse(status_code=400, content={"detail": "Employee ID must match the URL"})

    @app.exception_handler(PyMongoError)
    async def database_error_handler(request: Request, exc: PyMongoError):
        logger.error("MongoDB operation failed: %s", type(exc).__name__)
        return JSONResponse(status_code=503, content={"detail": "MongoDB is unavailable"})

    return app


app = create_app()
