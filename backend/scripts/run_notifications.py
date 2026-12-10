"""Run the due-task notification job once (useful for local demos and backfills).

Usage:
    python scripts/run_notifications.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import SessionLocal  # noqa: E402
from app.services import notification_service  # noqa: E402


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    with SessionLocal() as db:
        stats = notification_service.generate_due_notifications(db)

    print(
        f"Notifications for {stats['date']}: created={stats['created']} skipped={stats['skipped']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
