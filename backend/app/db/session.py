from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.core.config import get_settings
from app.db.database_url import normalize_database_url

settings = get_settings()

# Normalises provider URLs (e.g. Supabase postgres:// / pooler URLs) into
# asyncpg-ready form; a no-op for local SQLite/PostgreSQL URLs.
db_url, connect_args = normalize_database_url(settings.DATABASE_URL)
engine = create_async_engine(db_url, echo=False, connect_args=connect_args)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
