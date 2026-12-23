"""Unit tests for provider DATABASE_URL normalisation (Supabase-ready)."""
import ssl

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
    assert isinstance(args["ssl"], ssl.SSLContext)
    assert len(args["ssl"].get_ca_certs()) > 0


def test_supabase_direct_connection():
    url, args = normalize_database_url(
        "postgresql://postgres:secret@db.abcdefghij.supabase.co:5432/postgres"
    )
    assert url.startswith("postgresql+asyncpg://")
    assert isinstance(args["ssl"], ssl.SSLContext)
    # Session/direct connections may keep the prepared-statement cache.
    assert "statement_cache_size" not in args


def test_plain_postgres_port_6543_is_treated_as_pooler():
    _, args = normalize_database_url("postgresql://u:p@db.example.com:6543/db")
    assert args["statement_cache_size"] == 0


def test_empty_url_is_safe():
    assert normalize_database_url("") == ("", {})


def test_whitespace_and_quotes_from_pasting_are_trimmed():
    url, _ = normalize_database_url('  "postgresql://user:pass@localhost:5432/db"  ')
    assert url.startswith("postgresql+asyncpg://")


def test_placeholder_brackets_do_not_raise():
    # e.g. a dashboard connection string pasted with [YOUR-PASSWORD]
    # still in it: normalize must not raise (engine creation reports it).
    url, args = normalize_database_url(
        "postgresql://postgres:[YOUR-DATABASE-PASSWORD]@db.abcdefghij.supabase.co:5432/postgres"
    )
    assert isinstance(url, str)
    assert isinstance(args, dict)


def test_settings_trim_database_url_paste_artifacts():
    from app.core.config import Settings

    settings = Settings(DATABASE_URL='  "sqlite+aiosqlite:///./dev.db"  ', SECRET_KEY="x")
    assert settings.DATABASE_URL == "sqlite+aiosqlite:///./dev.db"


def test_supabase_hosts_also_trust_supabase_pooler_roots():
    # The shared pooler chains to Supabase's private roots, which are not
    # in public trust stores; non-Supabase hosts must not get them.
    _, pooler_args = normalize_database_url(
        "postgresql://postgres.abcdefghij:secret@aws-0-eu-central-1.pooler.supabase.com:6543/postgres"
    )
    _, other_args = normalize_database_url(
        "postgresql://user:pass@db.example.com:5432/db?sslmode=require"
    )
    assert len(pooler_args["ssl"].get_ca_certs()) > len(
        other_args["ssl"].get_ca_certs()
    )
