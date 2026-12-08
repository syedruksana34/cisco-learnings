from datetime import datetime

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from scripts.seed_demo_alerts import DEMO_MESSAGES, cleanup_demo_alerts, seed_demo_alerts


@pytest.fixture
def session_factory(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'demo.db'}")
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    engine.dispose()


def test_seed_repeatability_and_limited_cleanup(session_factory):
    with session_factory() as session:
        session.add_all([
            DeviceRow(device_id=f"device-{index}", name=f"Device {index}", device_type="router", ip_address=f"10.0.0.{index}", status="online")
            for index in range(1, 4)
        ])
        session.add(AlertRow(device_id="device-1", message="existing alert", timestamp=datetime(2026, 1, 1)))
        session.add(AlertRow(device_id="device-1", message="[DEMO H7] unrelated", timestamp=datetime(2026, 1, 1)))
        session.commit()

    inserted, skipped = seed_demo_alerts(session_factory)
    assert len(inserted) == 4 and skipped == 0
    assert seed_demo_alerts(session_factory) == ([], 4)
    with session_factory() as session:
        alerts = session.scalars(select(AlertRow).order_by(AlertRow.id)).all()
        demo = [alert for alert in alerts if alert.message in DEMO_MESSAGES]
        assert [alert.device_id for alert in demo] == ["device-1", "device-1", "device-2", "device-3"]
        assert len(alerts) == 6
    assert cleanup_demo_alerts(session_factory) == 4
    assert cleanup_demo_alerts(session_factory) == 0
    with session_factory() as session:
        assert session.scalars(select(AlertRow.message).order_by(AlertRow.id)).all() == ["existing alert", "[DEMO H7] unrelated"]
        assert len(session.scalars(select(DeviceRow)).all()) == 3


def test_seed_requires_three_devices_without_writing(session_factory):
    with pytest.raises(ValueError, match="three existing devices"):
        seed_demo_alerts(session_factory)
    with session_factory() as session:
        assert session.scalars(select(AlertRow)).all() == []