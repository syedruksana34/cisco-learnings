"""Back up SQLite and add repeatable Hands-on 7 demo alerts."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import sys
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.db.database import DATABASE_URL, create_database_engine, create_session_factory
from app.db.models import AlertRow, DeviceRow

DEMO_ALERTS = (
    (
        "Cisco-Core-Router-01",
        "[DEMO H7] core-router-1: Simulated interface packet loss.",
    ),
    (
        "Cisco-Core-Router-01",
        "[DEMO H7] core-router-2: Simulated repeated interface packet loss.",
    ),
    (
        "Branch-Router-02",
        "[DEMO H7] branch-router-1: Simulated link flap.",
    ),
)


def sqlite_database_path(database_url: str = DATABASE_URL) -> Path:
    url = make_url(database_url)
    if url.get_backend_name() != "sqlite" or not url.database or url.database == ":memory:":
        raise ValueError("A file-backed SQLite database is required for this script.")
    path = Path(url.database)
    return path.resolve() if path.is_absolute() else (Path.cwd() / path).resolve()


def create_database_backup(database_path: Path) -> Path:
    if not database_path.is_file():
        raise FileNotFoundError(f"Database does not exist: {database_path}")
    backup_directory = database_path.parent / "backups"
    backup_directory.mkdir(exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    backup_path = backup_directory / f"netpulse-before-demo-alerts-{timestamp}.db"
    source = sqlite3.connect(f"file:{quote(str(database_path))}?mode=ro", uri=True)
    destination = sqlite3.connect(backup_path)
    try:
        source.backup(destination)
        integrity = destination.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"SQLite backup integrity check failed: {integrity}")
    finally:
        source.close()
        destination.close()
    return backup_path


def seed_demo_alerts(session: Session) -> tuple[int, int, list[int]]:
    device_names = {device_name for device_name, _ in DEMO_ALERTS}
    matching_devices = session.scalars(
        select(DeviceRow).where(DeviceRow.name.in_(device_names))
    ).all()
    devices_by_name: dict[str, DeviceRow] = {}
    for device in matching_devices:
        if device.name in devices_by_name:
            raise RuntimeError(f"More than one device is named {device.name!r}.")
        devices_by_name[device.name] = device

    missing = sorted(device_names - devices_by_name.keys())
    if missing:
        raise RuntimeError(
            "Seed the Hands-on 5 devices before demo alerts; missing: "
            + ", ".join(missing)
        )

    now = datetime.now(timezone.utc)
    inserted_ids: list[int] = []
    skipped = 0
    for index, (device_name, message) in enumerate(DEMO_ALERTS):
        device = devices_by_name[device_name]
        existing = session.scalar(
            select(AlertRow).where(AlertRow.message == message)
        )
        if existing is not None:
            if existing.device_id != device.device_id:
                raise RuntimeError(
                    f"Demo alert key {message!r} belongs to a different device."
                )
            skipped += 1
            continue

        alert = AlertRow(
            device_id=device.device_id,
            message=message,
            timestamp=now - timedelta(seconds=len(DEMO_ALERTS) - index),
        )
        session.add(alert)
        session.flush()
        inserted_ids.append(alert.id)
    return len(inserted_ids), skipped, inserted_ids


def main() -> None:
    database_path = sqlite_database_path()
    backup_path = create_database_backup(database_path)
    engine = create_database_engine()
    try:
        session_factory = create_session_factory(engine)
        with session_factory.begin() as session:
            inserted, skipped, inserted_ids = seed_demo_alerts(session)
        print(f"Backup: {backup_path}")
        print(f"Inserted: {inserted}, skipped: {skipped}, alert IDs: {inserted_ids}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
