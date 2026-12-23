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
- Supabase hosts require TLS, so an SSL context backed by certifi's
  CA bundle is set for them (minimal serverless runtimes may lack a
  system trust store at OpenSSL's default paths).

This module is pure (no settings/database imports) so it is unit-testable
without a live database.
"""

import ssl
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from pathlib import Path

# Prefer the vendored Mozilla CA bundle shipped in this package: a
# first-party data file is always included in serverless bundles,
# whereas third-party package data files can be pruned by bundler
# dependency optimization. Fall back to certifi if it is absent.
_VENDORED_CA = Path(__file__).with_name("cacert.pem")
if _VENDORED_CA.is_file():
    _CA_FILE = str(_VENDORED_CA)
else:  # pragma: no cover - vendored file ships with the package
    try:
        import certifi

        _CA_FILE = certifi.where()
    except Exception:
        _CA_FILE = None

# Supabase's private root CAs: the shared pooler
# (*.pooler.supabase.com) chains to these roots, which are NOT in public
# trust stores (verification fails with "self-signed certificate in
# certificate chain"). Public certificates from supabase/cli
# (supabase-ca-templates); SHA-256 fingerprints verified against the
# published values.
_SUPABASE_CA_FILES = [
    _path
    for _path in (
        Path(__file__).with_name("prod-ca-2021.crt"),
        Path(__file__).with_name("prod-ca-2025.crt"),
    )
    if _path.is_file()
]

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
        # Explicit CA bundle: minimal serverless Python runtimes may
        # lack a system trust store at OpenSSL's default paths, which
        # makes verification fail even for publicly-signed certificates.
        # Supabase hosts additionally trust Supabase's private pooler
        # root CAs (see _SUPABASE_CA_FILES) — without them the pooler
        # chain fails with "self-signed certificate in certificate chain".
        context = (
            ssl.create_default_context(cafile=_CA_FILE)
            if _CA_FILE
            else ssl.create_default_context()
        )
        if is_supabase:
            for ca_file in _SUPABASE_CA_FILES:
                context.load_verify_locations(cafile=str(ca_file))
        connect_args.setdefault("ssl", context)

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
