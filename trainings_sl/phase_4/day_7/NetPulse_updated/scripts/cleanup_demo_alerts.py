"""Back up SQLite and remove only the Hands-on 7 demo alert rows."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.db.database import create_database_engine, create_session_factory
from app.db.models import AlertRow
from scripts.seed_demo_alerts import (
    DEMO_ALERTS,
    create_database_backup,
    sqlite_database_path,
)


def cleanup_demo_alerts(session: Session) -> int:
    demo_messages = [message for _, message in DEMO_ALERTS]
    result = session.execute(
        delete(AlertRow).where(AlertRow.message.in_(demo_messages))
    )
    return int(result.rowcount or 0)


def main() -> None:
    database_path = sqlite_database_path()
    backup_path = create_database_backup(database_path)
    engine = create_database_engine()
    try:
        session_factory = create_session_factory(engine)
        with session_factory.begin() as session:
            deleted = cleanup_demo_alerts(session)
        print(f"Backup: {backup_path}")
        print(f"Deleted demo alerts: {deleted}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
