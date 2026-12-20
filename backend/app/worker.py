"""Polling judge worker: drains queued submissions from the database.

The API also judges via a background task, so this worker is the
scale-out / crash-recovery path: run it as its own container
(``python -m app.worker``) and any submission left ``queued`` (e.g.
API restarted mid-judge) is picked up here. Claiming is a status flip
to ``running`` inside process_submission.
"""
from __future__ import annotations

import os
import time

from sqlalchemy import select

from . import models, services
from .config import load_settings
from .db import init_db, make_session_factory


def drain_once(SessionLocal, limit: int = 10) -> int:
    """Judge up to ``limit`` queued submissions. Returns count judged."""
    judged = 0
    with SessionLocal() as db:
        ids = list(db.scalars(
            select(models.Submission.id)
            .where(models.Submission.status == "queued")
            .order_by(models.Submission.id).limit(limit)))
    for sub_id in ids:
        with SessionLocal() as db:
            if services.process_submission(db, sub_id):
                judged += 1
    return judged


def main() -> None:
    settings = load_settings()
    engine, SessionLocal = make_session_factory(settings.database_url)
    init_db(engine)
    interval = float(os.environ.get("WORKER_POLL_SECONDS", "2"))
    print(f"judge worker polling every {interval}s "
          f"({'sqlite' if settings.is_sqlite else 'postgresql'})",
          flush=True)
    while True:
        try:
            drain_once(SessionLocal)
        except Exception as exc:  # keep the worker alive
            print(f"worker error: {exc}", flush=True)
        time.sleep(interval)


if __name__ == "__main__":
    main()
