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

from app.main import app as _fastapi_app  # noqa: E402

# Vercel's Python runtime detects the entrypoint by looking for a
# top-level ``app = ...`` assignment in this module.
app = _fastapi_app

__all__ = ["app"]
