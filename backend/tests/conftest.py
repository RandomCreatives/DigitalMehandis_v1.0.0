"""Isolated async database fixtures for the API tests.

Tests use a temporary SQLite database by default. Set TEST_DATABASE_URL to run
against a disposable PostgreSQL database; no administrative database commands
are issued and each test is rolled back.
"""

import os

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.db.base import Base
from app.db.session import get_db
from app.main import app


@pytest_asyncio.fixture(scope="session")
async def test_db_engine(tmp_path_factory):
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        database_path = tmp_path_factory.mktemp("database") / "test.db"
        database_url = f"sqlite+aiosqlite:///{database_path}"

    engine = create_async_engine(database_url)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    try:
        yield engine
    finally:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)
        await engine.dispose()


@pytest_asyncio.fixture
async def db_session(test_db_engine):
    """Give each test an outer transaction that is rolled back on teardown."""
    async with test_db_engine.connect() as connection:
        transaction = await connection.begin()
        session = AsyncSession(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        try:
            yield session
        finally:
            await session.close()
            await transaction.rollback()


@pytest_asyncio.fixture
async def client(db_session):
    async def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
