from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.core.config import get_settings
from app.db.database_url import normalize_database_url

_engine = None
_session_local = None


def get_engine():
    """Create the async engine on first use (not at import time).

    Deferring engine creation keeps module import — and therefore app
    startup and /health — working in serverless deployments even if the
    database dialect/driver or DATABASE_URL has a problem; such errors
    then surface per-request (handled as friendly 503s by the auth
    routes) instead of taking down every module at cold start.
    """
    global _engine
    if _engine is None:
        settings = get_settings()
        # Normalises provider URLs (e.g. Supabase postgres:// / pooler URLs)
        # into asyncpg-ready form; a no-op for local SQLite/PostgreSQL URLs.
        db_url, connect_args = normalize_database_url(settings.DATABASE_URL)
        _engine = create_async_engine(db_url, echo=False, connect_args=connect_args)
    return _engine


def get_session_local():
    """Return the shared async session factory, creating it on first use."""
    global _session_local
    if _session_local is None:
        _session_local = async_sessionmaker(get_engine(), expire_on_commit=False)
    return _session_local


def __getattr__(name):
    # Backwards-compatible lazy attributes for existing importers
    # (`from app.db.session import engine / AsyncSessionLocal`).
    if name == "engine":
        return get_engine()
    if name == "AsyncSessionLocal":
        return get_session_local()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


async def get_db() -> AsyncSession:
    async with get_session_local()() as session:
        yield session
