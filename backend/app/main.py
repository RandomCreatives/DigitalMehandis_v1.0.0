from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
from app.core.config import get_settings
from app.core.modules.loader import load_modules, _error_detail
from app.db.session import get_engine

settings = get_settings()

def create_app() -> FastAPI:
    app = FastAPI(
        title="Digital Mehandis API",
        description="Ethiopian Construction ERP — Modular Design",
        version="3.0.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_cors_origins(),
        allow_origin_regex=settings.cors_origin_regex(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Dynamically load all modules from app.modules. A module that fails
    # to import is recorded (and reported by /health) instead of aborting
    # startup — see app/core/modules/loader.py.
    failed_modules = load_modules(app, "app.modules", prefix="/api/v1")

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception):
        logger.exception("Unhandled API error")
        return JSONResponse(
            status_code=500,
            content={"detail": "The server had a problem. Please try again in a moment."},
        )

    @app.get("/health")
    async def health():
        # Readiness probe: creating the engine loads the DB dialect
        # (asyncpg) and parses DATABASE_URL without opening a
        # connection. This is the step that previously failed at import
        # time in the serverless bundle (NoSuchModuleError), taking
        # every module down; reporting it here separates "app up" from
        # "database driver/config OK".
        try:
            get_engine()
            database = {"engine_ok": True}
        except Exception as exc:  # noqa: BLE001 - diagnostic by design
            database = {"engine_ok": False, "error": _error_detail(exc)}
        return {
            "status": "ok",
            "service": "Digital Mehandis",
            "version": "3.0.0",
            "failed_modules": failed_modules,
            "failed_module_errors": getattr(app.state, "failed_module_errors", {}),
            "database": database,
        }

    return app

app = create_app()
