"""FastAPI entry point for the TrueScholar AI Reliability Verification Engine.

Exposes BOTH:
1. TrueScholar Shared Integration Contract (Harshini <-> Sneha):
   - POST /verify
   - GET  /health
2. Official HackWithAMYPO PS2 Required API Contract & Trust Dashboard API:
   - POST /api/v1/verify
   - GET  /api/v1/health
   - GET  /api/v1/sources
   - POST /api/v1/upload-document
   - GET  /api/v1/dashboard
   - GET  /api/v1/analytics
   - GET  /api/v1/models
   - GET  /api/v1/demo-scenarios
   - GET  /api/v1/evaluation
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.api.errors import generic_exception_handler, validation_exception_handler
from app.api.ps2_routes import router as ps2_router
from app.api.shared_routes import router as shared_router
from app.config import get_settings
from app.core.model_manager import ModelManager
from app.core.pipeline import VerificationPipeline
from app.logging_config import setup_logging
from app.storage.database import VerificationDatabase

logger = logging.getLogger(__name__)


def create_app(preload_models: bool | None = None) -> FastAPI:
    settings = get_settings()
    setup_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        logger.info("Starting %s v%s", settings.app_name, settings.app_version)
        should_preload = (
            settings.preload_models_on_startup
            if preload_models is None
            else preload_models
        )
        if should_preload:
            app.state.model_manager.load_all()
        else:
            logger.info("Model preloading skipped by configuration.")
        yield
        logger.info("Shutting down %s", settings.app_name)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Standalone, self-hosted, open-weight AI Hallucination Detection, "
            "Contradiction Analysis, Reliability Scoring, and Explainability Engine "
            "for TrueScholar (Team Pacers — HackWithAMYPO 2026 Grand Finale)."
        ),
        lifespan=lifespan,
    )

    # Wire dependencies cleanly on app.state
    db = VerificationDatabase(
        db_path=settings.resolve_path(settings.database_path),
        references_path=settings.resolve_path(settings.trusted_references_path),
    )
    model_manager = ModelManager(settings)
    pipeline = VerificationPipeline(settings=settings, model_manager=model_manager)

    app.state.settings = settings
    app.state.db = db
    app.state.model_manager = model_manager
    app.state.pipeline = pipeline

    # CORS for React Explainability Dashboard & Harshini's frontend
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Structured error handlers
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)

    # Mount both contract routers
    app.include_router(shared_router)
    app.include_router(ps2_router)

    @app.get("/", tags=["Service Info"])
    async def root():
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "team": "Pacers (Easwari Engineering College)",
            "developer": "Sneha A — AI Reliability, Hallucination Detection & Explainability Engineer",
            "contracts": {
                "shared_integration": {"verify": "POST /verify", "health": "GET /health"},
                "official_ps2": {"verify": "POST /api/v1/verify", "health": "GET /api/v1/health"},
            },
            "docs": "/docs",
            "models_available": app.state.model_manager.is_ready,
        }

    return app


app = create_app()
