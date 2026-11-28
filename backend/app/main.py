"""FastAPI application entrypoint for DocuMind AI."""

from contextlib import asynccontextmanager
import logging
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.dependencies import AppServices, build_services
from app.routes import documents, health, history, qa
from app.schemas.common import ErrorResponse
from app.utils.errors import AppError
from app.utils.logging_config import configure_logging

logger = logging.getLogger(__name__)


def create_app(services_override: Optional[AppServices] = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = services_override.settings if services_override else get_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.services = services_override or build_services(settings=settings)
        logger.info("%s backend started (model=%s)", settings.app_name, settings.nvidia_model)
        yield
        if services_override is None:
            app.state.services.db_manager.close()
        logger.info("%s backend shut down", settings.app_name)

    app = FastAPI(
        title=settings.app_name,
        description=settings.app_subtitle,
        version=settings.app_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        payload = ErrorResponse(
            error=exc.message,
            error_code=exc.error_code,
            details=exc.details,
        )
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump())

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        first_err = exc.errors()[0] if exc.errors() else {}
        field = ".".join(str(p) for p in first_err.get("loc", []))
        msg = first_err.get("msg", "Invalid request parameters.")
        readable = f"Invalid input ({field}): {msg}" if field else msg
        payload = ErrorResponse(
            error=readable,
            error_code="REQUEST_VALIDATION_ERROR",
        )
        return JSONResponse(status_code=422, content=payload.model_dump())

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", type(exc).__name__)
        payload = ErrorResponse(
            error="An unexpected internal server error occurred.",
            error_code="INTERNAL_SERVER_ERROR",
        )
        return JSONResponse(status_code=500, content=payload.model_dump())

    app.include_router(health.router)
    app.include_router(documents.router)
    app.include_router(qa.router)
    app.include_router(history.router)

    return app


app = create_app()
