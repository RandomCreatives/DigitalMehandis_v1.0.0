"""Vercel serverless entrypoint for the Digital Mehandis FastAPI app.

Vercel's Python runtime looks for an ASGI ``app`` in ``api/index.py`` when
the deployment root is ``backend/`` (see ``backend/vercel.json``). This
module only puts the backend directory on ``sys.path`` and re-exports the
existing application — all routing/business logic stays in ``app/``.

Caveats for serverless hosting (see docs/DEPLOYMENT_VERCEL_SUPABASE.md):
file uploads go to an ephemeral filesystem, so drawing uploads need
object storage (e.g. Supabase Storage) before production reliance, and
heavy dependencies (shapely, pdfplumber, ...) increase cold-start time
and bundle size. A long-lived Python host remains the safer backend
option; this entrypoint makes the Vercel option available and tested.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Force-include packages that SQLAlchemy/FastAPI load dynamically via
# importlib (database driver, greenlet bridges, bcrypt, email-validator)
# so bundlers that prune "unused" dependencies keep them in the
# serverless bundle. Guarded: a missing optional dep must not prevent
# the app (and /health) from starting.
try:
    import asyncpg  # noqa: F401,E402
except Exception:
    pass
try:
    import greenlet  # noqa: F401,E402
except Exception:
    pass
try:
    import bcrypt  # noqa: F401,E402
except Exception:
    pass
try:
    import email_validator  # noqa: F401,E402
except Exception:
    pass

from app.main import app as _fastapi_app  # noqa: E402

# Vercel's Python runtime detects the entrypoint by looking for a
# top-level ``app = ...`` assignment in this module.
app = _fastapi_app

__all__ = ["app"]
