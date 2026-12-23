import asyncio
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
from sqlalchemy import text
from app.core.config import get_settings
from app.core.modules.loader import load_modules, _error_detail
from app.db.database_url import normalize_database_url
from app.db.session import get_engine

settings = get_settings()


def _ssl_shape() -> dict:
    """Sanitized introspection of the SSL argument used for DB connections.

    Reports the argument type and, for an SSLContext, its verify mode
    and loaded CA count — enough to tell "CA bundle missing in bundle"
    (bool fallback) from "context present but chain rejected". Never
    includes certificate contents beyond counts.
    """
    try:
        _, connect_args = normalize_database_url(get_settings().DATABASE_URL or "")
        ssl_arg = connect_args.get("ssl")
        if ssl_arg is None or isinstance(ssl_arg, bool):
            return {"arg_type": type(ssl_arg).__name__, "value": ssl_arg}
        return {
            "arg_type": "SSLContext",
            "verify_mode": int(ssl_arg.verify_mode),
            "ca_certs": len(ssl_arg.get_ca_certs()),
        }
    except Exception as exc:  # noqa: BLE001 - diagnostics must never fail /health
        return {"shape_error": type(exc).__name__}


def _database_url_shape() -> dict:
    """Sanitized shape of DATABASE_URL for /health diagnostics.

    Reports scheme / normalized scheme / host class / port only —
    never credentials — so a misconfigured env var (e.g. a non-Postgres
    URL stored as DATABASE_URL, which SQLAlchemy rejects with a plain
    NoSuchModuleError) is diagnosable from /health alone.
    """
    try:
        raw = get_settings().DATABASE_URL or ""
        parsed = urlparse(raw.strip())
        try:
            hostname = parsed.hostname or ""
        except ValueError:
            # Unparseable authority (e.g. placeholder brackets left in a
            # pasted connection string); still report the scheme.
            return {
                "scheme": parsed.scheme or None,
                "normalized_scheme": None,
                "host_class": "unparseable",
                "port": None,
                "has_credentials": None,
                "user_format": None,
                "parse_error": "ValueError",
            }
        if "pooler.supabase.com" in hostname:
            host_class = "supabase-pooler"
        elif hostname.endswith("supabase.co"):
            host_class = "supabase-direct"
        elif hostname in {"localhost", "127.0.0.1"}:
            host_class = "localhost"
        elif hostname:
            host_class = "other"
        else:
            host_class = "none"
        try:
            port = parsed.port
        except ValueError:
            port = "invalid"
        normalized_url, _ = normalize_database_url(raw)
        username = parsed.username or ""
        if username.startswith("postgres."):
            user_format = "pooler"
        elif username == "postgres":
            user_format = "plain-postgres"
        elif username:
            user_format = "other"
        else:
            user_format = None
        return {
            "scheme": parsed.scheme or None,
            "normalized_scheme": urlparse(normalized_url).scheme or None,
            "host_class": host_class,
            "port": port,
            "has_credentials": bool(parsed.username),
            "user_format": user_format,
        }
    except Exception as exc:  # noqa: BLE001 - diagnostics must never fail /health
        return {"shape_error": type(exc).__name__}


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
        # Readiness probe, two stages:
        # 1. Engine creation loads the DB dialect (asyncpg) and parses
        #    DATABASE_URL — the step that previously failed at import
        #    time in the serverless bundle (NoSuchModuleError), taking
        #    every module down.
        # 2. A real SELECT 1 connection exercises what engine creation
        #    does not: greenlet bridging, TLS, and the pooler password
        #    login. Errors are reported by sanitized type chain only.
        database = {"url": _database_url_shape(), "ssl": _ssl_shape()}
        engine = None
        try:
            engine = get_engine()
            database["engine_ok"] = True
        except Exception as exc:  # noqa: BLE001 - diagnostic by design
            database["engine_ok"] = False
            database["connect_ok"] = False
            database["error"] = _error_detail(exc)

        if engine is not None:
            async def _probe_connection():
                async with engine.connect() as conn:
                    await conn.execute(text("SELECT 1"))

            try:
                await asyncio.wait_for(_probe_connection(), timeout=10)
                database["connect_ok"] = True
            except Exception as exc:  # noqa: BLE001 - diagnostic by design
                database["connect_ok"] = False
                database["error"] = _error_detail(exc)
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
