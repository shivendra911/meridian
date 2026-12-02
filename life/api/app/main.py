"""
FastAPI Application Entrypoint for Meridian Life Layer API.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from prometheus_client import make_asgi_app
import structlog

from app.core.config import settings
from app.database.session import init_db, engine
from app.api.router import api_router

log = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("life_api.startup", message="Initializing Meridian Life API")
    await init_db()
    yield
    log.info("life_api.shutdown", message="Disposing database connections")
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Standardized Error Handlers
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        code_map = {
            400: "bad_request",
            401: "unauthorized",
            403: "forbidden",
            404: "not_found",
            409: "conflict",
            422: "unprocessable_entity",
            500: "internal_server_error",
            503: "service_unavailable",
        }
        code = code_map.get(exc.status_code, "http_error")
        detail = exc.detail
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "detail": detail,
                "error": {
                    "code": code,
                    "message": detail if isinstance(detail, str) else "HTTP error",
                    "details": detail if not isinstance(detail, str) else None,
                },
            },
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        errors = exc.errors()
        return JSONResponse(
            status_code=422,
            content={
                "detail": errors,
                "error": {
                    "code": "validation_error",
                    "message": "Validation failed for request payload or query parameters",
                    "details": errors,
                },
            },
        )

    # Health probes
    @app.get("/api/v1/health/live", tags=["Health"])
    async def liveness():
        return {"status": "alive"}

    @app.get("/api/v1/health/ready", tags=["Health"])
    async def readiness():
        return {"status": "ready"}

    # Prometheus metrics
    app.mount("/metrics", make_asgi_app())

    # API Routers
    app.include_router(api_router, prefix="/api/v1")

    return app


app = create_app()
