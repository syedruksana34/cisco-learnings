import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base, create_session_dependency
from app.db.models import DeviceRow
from app.models import DeviceCreate, DeviceResponse
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def session_factory(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'repository.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    yield factory
    engine.dispose()


def make_device(device_id: str = "RTR-101", device_type: str = "router") -> DeviceCreate:
    return DeviceCreate(
        device_id=device_id,
        name="Branch Router",
        device_type=device_type,
        ip_address="192.168.10.1",
        status="online",
    )


def test_persistence_summary_and_single_offline_alert(session_factory) -> None:
    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(make_device())
        service.register(make_device("SW-102", "switch"))
        service.update_status("RTR-101", "offline")
        service.update_status("RTR-101", "offline")
        session.commit()

    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        summary = service.get_device_summary()
        assert summary.total_devices == 2
        assert summary.online_count == 1
        assert summary.offline_count == 1
        assert summary.device_types == ["router", "switch"]
        assert service.get("RTR-101").status == "offline"
        alerts = service.list_alerts()
        assert len(alerts) == 1
        assert alerts[0].device_id == "RTR-101"
        assert alerts[0].timestamp.utcoffset().total_seconds() == 0


def test_duplicate_and_missing_domain_errors(session_factory) -> None:
    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(make_device())
        session.commit()

    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        with pytest.raises(DeviceAlreadyExistsError):
            service.register(make_device())
        with pytest.raises(DeviceNotFoundError):
            service.get("missing")
        with pytest.raises(DeviceNotFoundError):
            service.update_status("missing", "offline")


def test_failed_status_and_alert_transaction_rolls_back(session_factory) -> None:
    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        repository.add_device(DeviceResponse(**make_device().model_dump()))
        session.commit()

    dependency = create_session_dependency(session_factory)
    session_generator = dependency()
    session = next(session_generator)
    service = DeviceService(SQLAlchemyDeviceRepository(session))
    service.update_status("RTR-101", "offline")

    with pytest.raises(RuntimeError, match="injected test failure"):
        session_generator.throw(RuntimeError("injected test failure"))

    with session_factory() as session:
        row = session.scalar(select(DeviceRow).where(DeviceRow.device_id == "RTR-101"))
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        assert row is not None
        assert row.status == "online"
        assert service.list_alerts() == []