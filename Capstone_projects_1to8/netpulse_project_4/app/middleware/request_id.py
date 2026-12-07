import re
import time
import uuid

import structlog
from fastapi import FastAPI, Request
from structlog.contextvars import bind_contextvars, clear_contextvars

from app.logging_config import safe_stack_trace


REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
logger = structlog.get_logger(__name__)


def valid_request_id(value: str | None) -> bool:
    return value is not None and REQUEST_ID_PATTERN.fullmatch(value) is not None


def install_request_id_middleware(application: FastAPI) -> None:
    @application.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        clear_contextvars()
        supplied_request_id = request.headers.get("X-Request-ID")
        request_id = (
            supplied_request_id
            if valid_request_id(supplied_request_id)
            else uuid.uuid4().hex
        )
        request.state.request_id = request_id
        bind_contextvars(request_id=request_id)
        started_at = time.perf_counter()
        status_code = 500

        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers["X-Request-ID"] = request_id
            return response
        except Exception as error:
            logger.exception(
                "request_failed",
                error_type=type(error).__name__,
                stack_trace=safe_stack_trace(error),
            )
            raise
        finally:
            route = request.scope.get("route")
            path = getattr(route, "path", request.url.path)
            logger.info(
                "request_completed",
                method=request.method,
                path=path,
                status_code=status_code,
                duration_ms=round((time.perf_counter() - started_at) * 1000, 3),
            )
            clear_contextvars()