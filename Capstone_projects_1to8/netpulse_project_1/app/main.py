from importlib.resources import files

from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles

from app.routes.devices import router


app = FastAPI(title="NetPulse", description="An in-memory device-monitoring API", docs_url=None)
app.mount("/swagger-ui", StaticFiles(directory=files("swagger_ui").joinpath("static")), name="swagger-ui")
app.include_router(router)


@app.get("/docs", include_in_schema=False)
def swagger_docs():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=f"{app.title} - Swagger UI",
        swagger_js_url="/swagger-ui/swagger-ui-bundle.js",
        swagger_css_url="/swagger-ui/swagger-ui.css",
        swagger_favicon_url="/swagger-ui/favicon-32x32.png",
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}