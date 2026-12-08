import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import delete, select
from sqlalchemy.orm import sessionmaker

from app.db.database import SessionLocal
from app.db.models import AlertRow, DeviceRow


DEMO_MESSAGES = (
    "[DEMO H7 01] Repeated connectivity interruption",
    "[DEMO H7 02] Repeated connectivity recovery",
    "[DEMO H7 03] Interface utilization threshold",
    "[DEMO H7 04] Device health check warning",
)


def seed_demo_alerts(session_factory: sessionmaker = SessionLocal) -> tuple[list[int], int]:
    with session_factory() as session:
        device_ids = session.scalars(select(DeviceRow.device_id).order_by(DeviceRow.device_id).limit(3)).all()
        if len(device_ids) < 3:
            raise ValueError("At least three existing devices are required; no alerts were added.")
        existing = set(session.scalars(select(AlertRow.message).where(AlertRow.message.in_(DEMO_MESSAGES))).all())
        inserted = []
        for index, message in enumerate(DEMO_MESSAGES):
            if message in existing:
                continue
            device_id = device_ids[0 if index < 2 else index - 1]
            alert = AlertRow(device_id=device_id, message=message, timestamp=datetime.now(timezone.utc))
            session.add(alert)
            session.flush()
            inserted.append(alert.id)
        session.commit()
        return inserted, len(existing)


def cleanup_demo_alerts(session_factory: sessionmaker = SessionLocal) -> int:
    with session_factory() as session:
        result = session.execute(delete(AlertRow).where(AlertRow.message.in_(DEMO_MESSAGES)))
        session.commit()
        return result.rowcount


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed or remove the four marked Hands-on 7 demo alerts.")
    parser.add_argument("--cleanup", action="store_true", help="Remove only this script's exact demo messages")
    args = parser.parse_args()
    if Path.cwd().resolve() != PROJECT_ROOT:
        parser.error("Run this command from the project root.")
    if not (PROJECT_ROOT / "netpulse.db").is_file() or not (PROJECT_ROOT / "netpulse.db.h7-backup").is_file():
        parser.error("An existing netpulse.db and netpulse.db.h7-backup are required before writing.")
    if args.cleanup:
        print(f"Removed {cleanup_demo_alerts()} demo alerts.")
    else:
        inserted, skipped = seed_demo_alerts()
        print(f"Inserted {len(inserted)} demo alerts (IDs: {inserted}); skipped {skipped} existing demo alerts.")


if __name__ == "__main__":
    main()