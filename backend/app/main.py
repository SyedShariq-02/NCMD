"""FastAPI application entrypoint for AI Vision Studio."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session, text

from app.api.v1.router import api_router
from app.core.config import FRONTEND_ASSETS_DIR, FRONTEND_INDEX_FILE, settings
from app.core.database import create_db_and_seed, engine
from app.core.errors import register_exception_handlers
from app.core.middleware import SecurityAndAuditMiddleware
from app.core.observability import ObservabilityMiddleware, metrics_registry


@asynccontextmanager
async def lifespan(_: FastAPI):
    create_db_and_seed()
    yield


def create_app() -> FastAPI:
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(SecurityAndAuditMiddleware)
    application.add_middleware(ObservabilityMiddleware)

    if FRONTEND_ASSETS_DIR.exists():
        application.mount(
            "/assets",
            StaticFiles(directory=str(FRONTEND_ASSETS_DIR)),
            name="assets",
        )

    @application.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/health/live", tags=["system"])
    def health_live() -> dict[str, str]:
        return {"status": "alive"}

    @application.get("/health/ready", tags=["system"])
    def health_ready() -> dict[str, str]:
        try:
            with Session(engine) as session:
                session.exec(text("SELECT 1"))
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"Database unavailable: {exc}") from exc
        return {"status": "ready", "database": "connected"}

    @application.get("/metrics", tags=["system"], include_in_schema=False)
    def prometheus_metrics() -> Response:
        return Response(
            content=metrics_registry.render_prometheus(),
            media_type="text/plain; version=0.0.4; charset=utf-8",
        )

    @application.get("/", include_in_schema=False)
    def frontend() -> FileResponse:
        return FileResponse(FRONTEND_INDEX_FILE)

    application.include_router(api_router, prefix=settings.api_v1_prefix)
    register_exception_handlers(application)
    return application


app = create_app()

# Seed the database on import for tests and non-ASGI startup paths.
create_db_and_seed()
