from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import DeviceRow
from app.models import DeviceCreate, DeviceResponse
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository


def main() -> None:
    with TemporaryDirectory() as temporary_directory:
        database_path = Path(temporary_directory) / "crud_demo.db"
        engine = create_engine(
            f"sqlite:///{database_path}",
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(bind=engine)
        session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
        device = DeviceCreate(
            device_id="DEMO-301",
            name="Demo Router",
            device_type="router",
            ip_address="192.168.30.1",
            status="online",
        )

        with session_factory() as session:
            created = SQLAlchemyDeviceRepository(session).add_device(
                DeviceResponse(**device.model_dump())
            )
            session.commit()
            print(f"Create: saved {created.device_id}")

        with session_factory() as session:
            found = SQLAlchemyDeviceRepository(session).get_device("DEMO-301")
            print(f"Read: found {found.device_id}")

        with session_factory() as session:
            updated = SQLAlchemyDeviceRepository(session).update_status("DEMO-301", "offline")
            session.commit()
            print(f"Update: {updated.device_id} status is {updated.status}")

        with session_factory() as session:
            row = session.scalar(select(DeviceRow).where(DeviceRow.device_id == "DEMO-301"))
            session.delete(row)
            session.commit()
            print("Delete: removed DEMO-301 from the temporary database")

        engine.dispose()


if __name__ == "__main__":
    main()