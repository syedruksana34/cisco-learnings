from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from importlib.resources import files

import structlog
from fastapi import FastAPI, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from app.db.database import create_db_tables
from app.logging_config import configure_logging, safe_device_id
from app.middleware.request_id import install_request_id_middleware
from app.routes.analytics import router as analytics_router
from app.routes.devices import router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError


logger = structlog.get_logger(__name__)


def create_app(schema_initializer: Callable[[], None] = create_db_tables) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        configure_logging()
        schema_initializer()
        yield

    application = FastAPI(
        title="NetPulse",
        description="A SQLite-backed device-monitoring API",
        docs_url=None,
        lifespan=lifespan,
    )
    install_request_id_middleware(application)
    application.mount(
        "/swagger-ui",
        StaticFiles(directory=files("swagger_ui").joinpath("static")),
        name="swagger-ui",
    )
    application.include_router(router)
    application.include_router(analytics_router)


    @application.exception_handler(DeviceAlreadyExistsError)
    async def device_already_exists_handler(
        request: Request, exc: DeviceAlreadyExistsError
    ) -> JSONResponse:
        device_id = str(exc.args[0]) if exc.args else "[invalid]"
        logger.warning(
            "device_already_exists",
            error_type=type(exc).__name__,
            device_id=safe_device_id(device_id),
        )
        return JSONResponse(
            status_code=409,
            content={"detail": "Device ID already exists"},
            headers={"X-Request-ID": request.state.request_id},
        )


    @application.exception_handler(DeviceNotFoundError)
    async def device_not_found_handler(
        request: Request, exc: DeviceNotFoundError
    ) -> JSONResponse:
        device_id = str(exc.args[0]) if exc.args else "[invalid]"
        logger.warning(
            "device_not_found",
            error_type=type(exc).__name__,
            device_id=safe_device_id(device_id),
        )
        return JSONResponse(
            status_code=404,
            content={"detail": "Device not found"},
            headers={"X-Request-ID": request.state.request_id},
        )


    @application.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, exc: Exception) -> PlainTextResponse:
        return PlainTextResponse(
            "Internal Server Error",
            status_code=500,
            headers={"X-Request-ID": request.state.request_id},
        )


    @application.get("/docs", include_in_schema=False)
    def swagger_docs():
        return get_swagger_ui_html(
            openapi_url=application.openapi_url,
            title=f"{application.title} - Swagger UI",
            swagger_js_url="/swagger-ui/swagger-ui-bundle.js",
            swagger_css_url="/swagger-ui/swagger-ui.css",
            swagger_favicon_url="/swagger-ui/favicon-32x32.png",
        )


    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return application


app = create_app()