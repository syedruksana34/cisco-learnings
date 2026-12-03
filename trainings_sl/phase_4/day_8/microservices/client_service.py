import os
from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request

DATABASE_SERVICE_URL = os.getenv("DATABASE_SERVICE_URL", "http://127.0.0.1:8001")


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(base_url=DATABASE_SERVICE_URL, timeout=5.0) as client:
        app.state.http_client = client
        yield


app = FastAPI(title="Employee Client Service", lifespan=lifespan)


def get_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.http_client


async def fetch_employees(path: str, client: httpx.AsyncClient):
    try:
        response = await client.get(path)
        if response.status_code == 404:
            raise HTTPException(status_code=404, detail="Employee not found")
        response.raise_for_status()
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail="Database service timed out") from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=503, detail="Database service is unavailable") from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail="Database service returned an error") from exc

    try:
        return response.json()
    except ValueError as exc:
        raise HTTPException(status_code=502, detail="Database service returned invalid JSON") from exc


@app.get("/employees")
async def list_employees(client: httpx.AsyncClient = Depends(get_client)):
    return await fetch_employees("/employees", client)


@app.get("/employees/{employee_id}")
async def get_employee(employee_id: int, client: httpx.AsyncClient = Depends(get_client)):
    return await fetch_employees(f"/employees/{employee_id}", client)
