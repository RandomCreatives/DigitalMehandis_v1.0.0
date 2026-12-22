# Deployment: Vercel (frontend) + Supabase (database)

Date: 2026-12-21 · Status: **code-side setup complete and locally tested;
Supabase project `DigitalMehandis` (eu-west-2) created and schema applied
2026-12-22 (migration `initial_digital_mehandis_schema`: 31 tables, Row
Level Security enabled on all). Remaining manual steps: provider env vars
and deployments (see below).**

## Target architecture

```
Browser
  │
  ├─► Vercel ................ Frontend (Next.js, this repo's frontend/)
  │     NEXT_PUBLIC_API_URL ─┐
  │                          ▼
  ├─► Backend host .......... FastAPI (this repo's backend/)
  │     DATABASE_URL, SECRET_KEY, FRONTEND_URL
  │                          │
  └──────────────────────────▼
        Supabase (PostgreSQL)  Managed Postgres database
```

Notes:

- **Supabase is used as managed PostgreSQL only** in this setup. The app
  keeps its own JWT auth and its own upload handling; Supabase Auth/Storage
  are not adopted (see "Known limitations").
- The backend can run on a long-lived Python host (Render/Railway/Fly.io —
  **recommended**) or, experimentally, as a Vercel serverless function using
  the prepared `backend/api/index.py` + `backend/vercel.json`.
- Never paste database passwords, `SECRET_KEY` values, or provider tokens
  into Git, tickets where others can read them, or chat. Put them only in
  each provider's dashboard environment settings (and your local `.env`).

## What is already prepared in this repo

| Piece | Where | Verified |
|---|---|---|
| Vercel config for the frontend | `frontend/vercel.json` (`framework: nextjs`) | Production build passes |
| Vercel serverless backend entrypoint | `backend/api/index.py`, `backend/vercel.json`, `backend/.python-version` (Python 3.12 managed runtime, 60 s functions, catch-all rewrite) | Unit test: entrypoint serves `GET /health` |
| Supabase-ready `DATABASE_URL` handling | `backend/app/db/database_url.py` + `session.py` (normalises `postgres://`, strips `sslmode`, disables asyncpg prepared-statement cache on the 6543 transaction pooler, enables TLS for Supabase hosts) | Unit tests for direct + pooler URLs |
| Schema ownership | Existing Alembic migrations (`backend/app/db/migrations`) — run against Supabase; no separate Supabase-CLI migration set to drift out of sync | Backend test suite (23+ tests) uses the same models |
| Env var templates | `backend/.env.example`, `frontend/.env.example` | — |

## One-time manual setup (only you can do this — accounts are yours)

### 1. Supabase — create the database project

1. Sign up / log in at <https://supabase.com>, **New project**.
2. Pick a region close to your users (e.g. **Frankfurt `eu-central-1`**),
   set a strong database password, and save it in a password manager.
3. Wait for provisioning, then open **Connect** (top bar) / **Database →
   Connection string** and copy:
   - **Session pooler** (port `5432`) — use this for a long-lived backend host.
   - **Transaction pooler** (port `6543`) — use this for serverless/short-lived
     backend connections. The app handles both (see `database_url.py`).

### 2. Schema — already applied to the `DigitalMehandis` project

The 31-table schema was generated from the SQLAlchemy models and applied
2026-12-22 as Supabase migration `initial_digital_mehandis_schema`, with
Row Level Security enabled on every table (no permissive policies: the
backend connects directly as the table owner via the pooler; the public
PostgREST roles get no access). Verify in the Supabase dashboard
(**Table Editor**) — all app tables in the `public` schema.

For any *fresh* Supabase project, apply the schema the same way, or from
your machine against its connection string (never commit `.env`):

```bash
cd backend
pip install -r requirements-dev.txt   # runtime deps + alembic/test tooling
# put the Supabase URL in backend/.env as DATABASE_URL
alembic upgrade head
python -m app.utils.seed_rates   # optional: load the Ethiopian rate library
```

### 3. Deploy the backend

**Option A — long-lived Python host (recommended): Render / Railway / Fly.io**

- Root directory: `backend/`
- Build: `pip install -r requirements.txt`
- Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
  (use the platform-provided `$PORT`; locally it is `8000`)
- Health check path: `/health`
- Environment variables:

  | Variable | Value |
  |---|---|
  | `DATABASE_URL` | Supabase pooler connection string |
  | `SECRET_KEY` | Long random value, e.g. `openssl rand -hex 32` |
  | `FRONTEND_URL` | Your Vercel frontend URL (step 4; set a placeholder first if needed, then update) |

**Option B — Vercel serverless (experimental, already wired)**

- Create a *separate* Vercel project with **Root Directory = `backend/`**.
  `backend/vercel.json` + `backend/api/index.py` are ready; they use
  Vercel's managed Python 3.12 runtime (see `backend/.python-version`)
  with 60-second functions, and all routes are rewritten to the FastAPI app.
- Set the same three environment variables as above.
- Caveats: ephemeral filesystem (uploads do not persist — see limitations),
  heavier cold starts/bundle from `ezdxf` (keep `requirements.txt`
  runtime-only — dev/test/migration deps and the `pdfplumber`/`reportlab`
  PDF extras live in `requirements-dev.txt` — so the bundle stays under
  Vercel's size limit; PDF text extraction and PDF export are therefore
  unavailable on Vercel, while DXF/Excel paths work), function
  time limits on long exports.

### 4. Deploy the frontend on Vercel

1. On <https://vercel.com>, **Add New → Project**, import this repository.
2. Set **Root Directory = `frontend/`** (framework auto-detects Next.js;
   `frontend/vercel.json` is already present).
3. Environment variables:

   | Variable | Value |
   |---|---|
   | `NEXT_PUBLIC_API_URL` | Public backend URL, **without** `/api/v1` (the app appends it), e.g. `https://your-backend.example.com` |

4. Deploy. Copy the assigned `*.vercel.app` domain into the backend's
   `FRONTEND_URL` and redeploy/restart the backend so CORS allows it.

### 5. Verify end-to-end (the "test everything" checklist)

- [ ] `GET https://<backend>/health` → `{"status": "ok", ...}`
- [ ] `https://<backend>/api/docs` loads the FastAPI docs
- [ ] Open the Vercel frontend URL → register → log in
- [ ] Create a project; open **Bar Schedule → Beam Detailing**, run the
      example beam (4.0 m, 250×500, 4Ø16 + 2Ø12 + Ø8@200) → 42.818 kg,
      save to BBS, sync to suggestions, approve in Suggestions
- [ ] Supabase **Table Editor / Logs** show the new rows; backend provider
      logs show no connection/TLS errors

## Local testing of the deployment wiring (no accounts needed)

```bash
# Backend incl. Supabase URL handling + Vercel entrypoint tests
cd backend
DATABASE_URL='sqlite+aiosqlite:///:memory:' SECRET_KEY='test-secret' pytest -q

# Frontend production build (same build Vercel runs)
cd ../frontend && npm ci && npm run build
```

To simulate the hosted topology locally, run uvicorn with a Supabase-shaped
`DATABASE_URL` (pooler host/port) — the app normalises it via
`app/db/database_url.py`; a connection is only opened when a query runs.

## Known limitations (next steps, in order)

1. **Uploads are local-disk based** (`UPLOAD_DIR`). On serverless/ephemeral
   hosts they vanish. Before relying on drawing uploads in production, move
   file storage to Supabase Storage (or S3-compatible) behind the existing
   file-handler interface.
2. **Auth is the app's own JWT** (Bearer tokens in the browser). Fine for
   this setup; migrating to Supabase Auth is a separate, deliberate change.
3. **Free-tier limits change** — check current Vercel/Supabase/backend-host
   quotas (function duration, egress, pooler connections) before launch.
4. **Database migrations are manual** (`alembic upgrade head` per deploy) —
   later, wire this into the backend host's release command, run once.
