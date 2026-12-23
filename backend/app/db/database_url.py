"""Database URL normalisation for local PostgreSQL, SQLite, and Supabase.

Supabase (and other hosted Postgres providers) hand out URLs in several
shapes that SQLAlchemy's asyncpg dialect does not accept verbatim:

- ``postgres://`` / ``postgresql://`` schemes (must become
  ``postgresql+asyncpg://`` for the async driver)
- ``?sslmode=require`` query parameters (psycopg-style; asyncpg rejects
  unknown ``sslmode`` arguments)
- Transaction-pooler endpoints (Supavisor, port 6543): asyncpg's prepared
  statement cache must be disabled there, or pooled connections fail with
  "prepared statement does not exist" errors.
- Supabase hosts require TLS, so ``ssl=True`` is set for them.

This module is pure (no settings/database imports) so it is unit-testable
without a live database.
"""

from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

_ASYNCPG_SCHEME = "postgresql+asyncpg"
_PSYCOPG_ONLY_PARAMS = {"sslmode", "pgbouncer"}


def normalize_database_url(url: str) -> tuple[str, dict]:
    """Return ``(asyncpg-ready URL, connect_args)`` for a database URL.

    SQLite and unrecognised schemes are returned unchanged with no
    connect args.
    """
    # Tolerate copy/paste accidents in env vars (surrounding whitespace
    # or quotes) — a common cause of production DATABASE_URL failures.
    if isinstance(url, str):
        url = url.strip()
        if len(url) >= 2 and url[0] == url[-1] and url[0] in {"'", '"'}:
            url = url[1:-1].strip()

    if not url or "://" not in url:
        return url, {}

    try:
        parsed = urlparse(url)
    except ValueError:
        # Malformed authority (e.g. unencoded brackets in credentials);
        # return unchanged so the caller surfaces a clear error at
        # engine creation instead of crashing here during diagnostics.
        return url, {}
    if parsed.scheme not in {"postgres", "postgresql", _ASYNCPG_SCHEME}:
        return url, {}

    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    sslmode = query.pop("sslmode", None)
    for param in _PSYCOPG_ONLY_PARAMS:
        query.pop(param, None)

    try:
        hostname = parsed.hostname or ""
        port = parsed.port
    except ValueError:
        return url, {}
    is_supabase = "supabase" in hostname
    is_pooler = "pooler.supabase.com" in hostname or port == 6543

    connect_args: dict = {}
    if is_pooler:
        # Transaction pooling reuses connections across clients; prepared
        # statements_cached by asyncpg may not exist on the next checkout.
        connect_args["statement_cache_size"] = 0
    if is_supabase or sslmode == "require":
        connect_args.setdefault("ssl", True)

    normalized = urlunparse(
        (
            _ASYNCPG_SCHEME,
            parsed.netloc,
            parsed.path,
            parsed.params,
            urlencode(query),
            parsed.fragment,
        )
    )
    return normalized, connect_args
