"""Unit tests for provider DATABASE_URL normalisation (Supabase-ready)."""
from app.db.database_url import normalize_database_url


def test_sqlite_url_unchanged():
    url, args = normalize_database_url("sqlite+aiosqlite:///./dev.db")
    assert url == "sqlite+aiosqlite:///./dev.db"
    assert args == {}


def test_postgres_scheme_becomes_asyncpg():
    url, args = normalize_database_url("postgresql://user:pass@localhost:5432/db")
    assert url.startswith("postgresql+asyncpg://")
    assert args == {}


def test_legacy_postgres_scheme_becomes_asyncpg():
    url, _ = normalize_database_url("postgres://user:pass@localhost:5432/db")
    assert url.startswith("postgresql+asyncpg://")


def test_supabase_transaction_pooler():
    # Supavisor transaction mode: port 6543, ?sslmode=require, user includes project ref
    url, args = normalize_database_url(
        "postgres://postgres.abcdefghij:secret@aws-0-eu-central-1.pooler.supabase.com:6543/postgres?sslmode=require"
    )
    assert url.startswith("postgresql+asyncpg://")
    assert "sslmode" not in url
    assert args["statement_cache_size"] == 0
    assert args["ssl"] is True


def test_supabase_direct_connection():
    url, args = normalize_database_url(
        "postgresql://postgres:secret@db.abcdefghij.supabase.co:5432/postgres"
    )
    assert url.startswith("postgresql+asyncpg://")
    assert args["ssl"] is True
    # Session/direct connections may keep the prepared-statement cache.
    assert "statement_cache_size" not in args


def test_plain_postgres_port_6543_is_treated_as_pooler():
    _, args = normalize_database_url("postgresql://u:p@db.example.com:6543/db")
    assert args["statement_cache_size"] == 0


def test_empty_url_is_safe():
    assert normalize_database_url("") == ("", {})
