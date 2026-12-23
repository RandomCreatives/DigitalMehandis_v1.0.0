import importlib
import pkgutil
import ssl

from fastapi import FastAPI, APIRouter
from loguru import logger

# Static imports of every feature module.
#
# These are intentionally redundant with the dynamic discovery in
# load_modules() below. Vercel's Python runtime traces the entrypoint's
# static import graph to decide which source files and dependencies to
# bundle into the serverless function; modules reached only through
# importlib name strings are invisible to that tracing and get pruned
# from the deployed bundle, which crashed every function invocation
# (HTTP 500 INTERNAL_FUNCTION_INVOCATION_FAILED, including /health).
#
# The per-module try/except guards keep one broken optional module from
# preventing the remaining modules — and /health — from loading.
# load_modules() re-attempts each import dynamically, logs any failure,
# and records it on ``app.state.failed_modules`` (surfaced by /health).
try:
    from app.modules import audit  # noqa: F401
except Exception:
    pass
try:
    from app.modules import auth  # noqa: F401
except Exception:
    pass
try:
    from app.modules import bbs  # noqa: F401
except Exception:
    pass
try:
    from app.modules import boq  # noqa: F401
except Exception:
    pass
try:
    from app.modules import boq_items  # noqa: F401
except Exception:
    pass
try:
    from app.modules import calibration  # noqa: F401
except Exception:
    pass
try:
    from app.modules import cost_library  # noqa: F401
except Exception:
    pass
try:
    from app.modules import drawings  # noqa: F401
except Exception:
    pass
try:
    from app.modules import elements  # noqa: F401
except Exception:
    pass
try:
    from app.modules import measurements  # noqa: F401
except Exception:
    pass
try:
    from app.modules import projects  # noqa: F401
except Exception:
    pass
try:
    from app.modules import rate_matching  # noqa: F401
except Exception:
    pass
try:
    from app.modules import rates  # noqa: F401
except Exception:
    pass
try:
    from app.modules import takeoff  # noqa: F401
except Exception:
    pass


def _error_detail(exc: BaseException) -> str:
    """Summarise an import failure chain with exception TYPE names only.

    Messages are never included (they may embed connection strings);
    for ``ModuleNotFoundError`` the missing module name is included,
    which is safe and usually pinpoints the root cause (e.g. a pruned
    ``asyncpg``/``greenlet`` in a serverless bundle).
    """
    def label(err: BaseException) -> str:
        text = type(err).__name__
        missing = getattr(err, "name", None)
        if isinstance(err, ImportError) and missing:
            text += f"(missing:{missing})"
        if isinstance(err, ssl.SSLCertVerificationError):
            # Standard OpenSSL strings only (e.g. "unable to get local
            # issuer certificate", "Hostname mismatch") — safe to expose
            # and highly diagnostic for TLS failures.
            message = getattr(err, "verify_message", None) or getattr(
                err, "strerror", None
            )
            if message:
                text += f" verify={message!r}"
        sqlstate = getattr(err, "sqlstate", None)
        if sqlstate:
            # Postgres/Supavisor server errors carry a SQLSTATE code and
            # a server-generated message (never credentials) — safe and
            # decisive for auth/tenant failures.
            text += f" sqlstate={sqlstate}"
            server_message = getattr(err, "message", None)
            if server_message:
                text += f" msg={str(server_message)[:80]!r}"
        if isinstance(err, OSError) and not isinstance(err, ssl.SSLError):
            # OS-level network failures (e.g. ENETUNREACH reaching an
            # IPv6-only direct database host from an IPv4-only serverless
            # runtime) — errno/strerror are safe (never credentials)
            # and decisive. SSL errors are covered by verify= above.
            if err.errno is not None:
                text += f" errno={err.errno}"
            if err.strerror:
                text += f" strerror={err.strerror!r}"
        return text

    parts = [label(exc)]
    # SQLAlchemy wraps DBAPI errors (e.g. bad pooler password) in
    # DBAPIError.orig — include its type (never its message/args).
    orig = getattr(exc, "orig", None)
    if orig is not None:
        parts.append(label(orig))
    cause = exc.__cause__
    hops = 0
    while cause is not None and hops < 3:
        parts.append(label(cause))
        cause = cause.__cause__
        hops += 1
    return " caused by ".join(parts)


def load_modules(app: FastAPI, modules_package: str, prefix: str = "/api/v1") -> list[str]:
    """
    Discover and register top-level feature modules.

    Nested routers must be included by their parent module. Loading them again
    here would register duplicate routes.

    A module that fails to import is logged and recorded on
    ``app.state.failed_modules`` (and returned; exception type names in
    ``app.state.failed_module_errors``) instead of aborting app
    startup: in the serverless deployment one optional feature module
    must not take down authentication and /health with it. Locally, all
    modules are expected to load and ``failed_modules`` stays empty
    (asserted by the test suite).
    """
    package = importlib.import_module(modules_package)
    failures: list[str] = []
    failed_errors: dict[str, str] = {}

    for _, module_name, _ in pkgutil.iter_modules(
        package.__path__, package.__name__ + "."
    ):
        try:
            mod = importlib.import_module(module_name)
            router = getattr(mod, "router", None)

            if isinstance(router, APIRouter):
                app.include_router(router, prefix=prefix)
                logger.info(f"Successfully loaded module: {module_name}")
        except Exception as exc:
            logger.exception(f"Failed to load module {module_name}")
            failures.append(module_name)
            # Exception type chain only (never messages — they may
            # contain connection details); enough to diagnose missing
            # deps vs bad configuration from /health in production.
            failed_errors[module_name] = _error_detail(exc)

    app.state.failed_modules = failures
    app.state.failed_module_errors = failed_errors
    if failures:
        logger.error(
            "API started in degraded mode; failed module(s): "
            + ", ".join(failures)
        )
    return failures
