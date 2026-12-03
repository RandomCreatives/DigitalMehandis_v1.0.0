#!/usr/bin/env python3
"""
Load a normalised rate payload into the rate library.

    # import (or update in place) the current booklet
    python scripts/import_rate_set.py

    # import a specific payload
    python scripts/import_rate_set.py --file ../data/rates/normalized/rates_normalized.json

    # freeze it, because it has priced a submitted tender
    python scripts/import_rate_set.py --lock --reason "priced tender T-2026-014"

Re-running is safe: the import is idempotent, keyed on (item_no, description,
unit) within the publication. A locked set refuses to change unless
``--allow-locked`` is passed deliberately.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.db import models, models_cost, models_phase2, models_phase3  # noqa: E402,F401
from app.services.rate_library_service import (  # noqa: E402
    RateSetLockedError,
    RateSetNotFoundError,
    get_active_rate_set,
    import_normalized_rates,
    lock_rate_set,
    rate_set_stats,
)

DEFAULT_PAYLOAD = ROOT.parent / "data" / "rates" / "normalized" / "rates_normalized.json"


async def run(args: argparse.Namespace) -> int:
    settings = get_settings()
    engine = create_async_engine(settings.DATABASE_URL)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    try:
        async with session_factory() as db:
            if not args.lock:
                report = await import_normalized_rates(
                    db,
                    args.file,
                    allow_locked=args.allow_locked,
                    prune_missing=args.prune_missing,
                )
                await db.commit()
                print(json.dumps(report.summary(), indent=2))
                stats = await rate_set_stats(db, report.rate_source_id)
                print(json.dumps(stats, indent=2))
                if not args.no_lock:
                    await lock_rate_set(
                        db,
                        report.rate_source_id,
                        reason=args.reason or "imported by scripts/import_rate_set.py",
                    )
                    await db.commit()
                    print("locked: this set will now refuse re-imports")
                return 0

            active = await get_active_rate_set(db)
            if active is None:
                print("No active rate set to lock.", file=sys.stderr)
                return 1
            source = await lock_rate_set(db, active.id, reason=args.reason or "locked")
            await db.commit()
            print(f"locked {source.title!r}: {source.locked_reason}")
            return 0

    except RateSetLockedError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    except RateSetNotFoundError as exc:
        print(f"not found: {exc}", file=sys.stderr)
        return 1
    finally:
        await engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", default=str(DEFAULT_PAYLOAD),
                        help="normalised payload (default: %(default)s)")
    parser.add_argument("--lock", action="store_true",
                        help="lock the active rate set instead of importing")
    parser.add_argument("--no-lock", action="store_true",
                        help="import without locking (for a working draft)")
    parser.add_argument("--allow-locked", action="store_true",
                        help="override a lock; changes history deliberately")
    parser.add_argument("--prune-missing", action="store_true",
                        help="delete rows absent from the payload")
    parser.add_argument("--reason", default=None, help="reason recorded when locking")

    args = parser.parse_args()
    if not Path(args.file).exists() and not args.lock:
        print(f"No such payload: {args.file}", file=sys.stderr)
        return 1
    return asyncio.run(run(args))


if __name__ == "__main__":
    raise SystemExit(main())
