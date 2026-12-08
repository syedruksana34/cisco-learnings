import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.models import DeviceResponse
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from scripts.seed_devices import seed_devices


@pytest.fixture
def session_factory(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'seed.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    yield factory
    engine.dispose()


def test_seed_is_idempotent_and_preserves_existing_device(session_factory) -> None:
    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        repository.add_device(
            DeviceResponse(
                device_id="legacy-uuid-record",
                name="Existing Customer Device",
                device_type="server",
                ip_address="172.16.1.50",
                status="online",
            )
        )
        session.commit()

    assert seed_devices(session_factory) == (15, 0)
    assert seed_devices(session_factory) == (0, 15)

    with session_factory() as session:
        devices = SQLAlchemyDeviceRepository(session).list_devices()
        assert len(devices) == 16
        original = next(device for device in devices if device.device_id == "legacy-uuid-record")
        assert original.name == "Existing Customer Device"
        assert str(original.ip_address) == "172.16.1.50"