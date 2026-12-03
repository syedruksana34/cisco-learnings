import os
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Request, Response

SERVICE_URLS = {
    "database": os.getenv("DATABASE_SERVICE_URL", "http://127.0.0.1:8001"),
    "client": os.getenv("CLIENT_SERVICE_URL", "http://127.0.0.1:8002"),
}
HOP_BY_HOP_HEADERS = {
    b"connection",
    b"keep-alive",
    b"proxy-authenticate",
    b"proxy-authorization",
    b"te",
    b"trailer",
    b"transfer-encoding",
    b"upgrade",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(timeout=5.0) as client:
        app.state.http_client = client
        yield


app = FastAPI(title="Microservices API Gateway", lifespan=lifespan)


@app.get("/")
def root():
    return {
        "message": "API gateway is running",
        "database_employees": "/database/employees",
        "client_employees": "/client/employees",
        "docs": "/docs",
    }


def forward_headers(headers, excluded=()):
    connection_headers = {
        name.strip().lower()
        for key, value in headers
        if key.lower() == b"connection"
        for name in value.split(b",")
    }
    blocked = HOP_BY_HOP_HEADERS | connection_headers | set(excluded)
    return [(key, value) for key, value in headers if key.lower() not in blocked]


@app.api_route("/{service}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
@app.api_route("/{service}/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
async def proxy(service: str, request: Request, path: str = ""):
    if service not in SERVICE_URLS:
        raise HTTPException(status_code=404, detail="Unknown service")

    url = httpx.URL(SERVICE_URLS[service]).copy_with(
        path=f"/{path}", query=request.scope["query_string"] or None
    )
    upstream_request = httpx.Request(
        request.method,
        url,
        headers=forward_headers(request.headers.raw, {b"host", b"content-length"}),
        content=await request.body(),
    )
    try:
        upstream = await request.app.state.http_client.send(upstream_request)
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail=f"{service} service timed out") from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=503, detail=f"{service} service is unavailable") from exc

    response = Response(content=upstream.content, status_code=upstream.status_code)
    response.raw_headers.extend(
        forward_headers(
            upstream.headers.raw, {b"content-length", b"content-encoding"}
        )
    )
    return response
