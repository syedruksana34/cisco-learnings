from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import or_, select
from sqlalchemy.orm import sessionmaker

from app.db.database import SessionLocal, create_db_tables
from app.db.models import DeviceRow
from app.logging_config import configure_logging
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService


SEED_DEVICES = [
    ("SEED-RTR-6011", "Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    ("SEED-RTR-6012", "Branch-Router-02", "router", "192.168.60.12", "offline"),
    ("SEED-RTR-6013", "Office-Router-03", "router", "192.168.60.13", "online"),
    ("SEED-RTR-6014", "Edge-Router-04", "router", "192.168.60.14", "online"),
    ("SEED-RTR-6015", "Lab-Router-05", "router", "192.168.60.15", "offline"),
    ("SEED-SW-2021", "Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    ("SEED-SW-2022", "Floor-Switch-02", "switch", "10.20.60.22", "online"),
    ("SEED-SW-2023", "Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    ("SEED-SW-2024", "Lab-Switch-04", "switch", "10.20.60.24", "online"),
    ("SEED-SW-2025", "Access-Switch-05", "switch", "10.20.60.25", "online"),
    ("SEED-SRV-1631", "App-Server-01", "server", "172.16.60.31", "online"),
    ("SEED-SRV-1632", "Database-Server-02", "server", "172.16.60.32", "online"),
    ("SEED-SRV-1633", "Backup-Server-03", "server", "172.16.60.33", "offline"),
    ("SEED-SRV-1634", "File-Server-04", "server", "172.16.60.34", "online"),
    ("SEED-SRV-1635", "Monitoring-Server-05", "server", "172.16.60.35", "online"),
]


def seed_devices(
    session_factory: sessionmaker = SessionLocal,
) -> tuple[int, int]:
    inserted = 0
    skipped = 0
    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        service = DeviceService(repository)
        try:
            for device_id, name, device_type, ip_address, status in SEED_DEVICES:
                existing = session.scalar(
                    select(DeviceRow).where(
                        or_(
                            DeviceRow.device_id == device_id,
                            DeviceRow.name == name,
                            DeviceRow.ip_address == ip_address,
                        )
                    )
                )
                if existing is not None:
                    skipped += 1
                    continue

                service.register(
                    DeviceCreate(
                        device_id=device_id,
                        name=name,
                        device_type=device_type,
                        ip_address=ip_address,
                        status=status,
                    )
                )
                inserted += 1
            session.commit()
        except BaseException:
            session.rollback()
            raise

    return inserted, skipped


def main() -> None:
    configure_logging()
    create_db_tables()
    inserted, skipped = seed_devices()
    print(f"Inserted {inserted} demo devices; skipped {skipped} existing devices.")


if __name__ == "__main__":
    main()