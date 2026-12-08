from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from app.repositories.analytics_repository import AnalyticsRepository


def test_analytics_grouping_joins_and_latest_tie():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([
            DeviceRow(device_id="r1", name="Router", device_type="router", ip_address="10.0.0.1", status="offline"),
            DeviceRow(device_id="r2", name="Router 2", device_type="router", ip_address="10.0.0.2", status="online"),
            DeviceRow(device_id="s1", name="Switch", device_type="switch", ip_address="10.0.0.3", status="online"),
            AlertRow(device_id="r1", message="first", timestamp=datetime(2026, 1, 1)),
            AlertRow(device_id="r1", message="second", timestamp=datetime(2026, 1, 2)),
            AlertRow(device_id="r1", message="tie winner", timestamp=datetime(2026, 1, 2)),
            AlertRow(device_id="s1", message="switch alert", timestamp=datetime(2026, 1, 3)),
            AlertRow(device_id="missing", message="orphan", timestamp=datetime(2026, 1, 4)),
        ])
        session.commit()
        result = AnalyticsRepository(session).get_device_analytics()
        assert (result.total_devices, result.online_count, result.offline_count) == (3, 2, 1)
        assert [group.model_dump() for group in result.device_types] == [
            {"device_type": "router", "online": 1, "offline": 1, "total": 2},
            {"device_type": "switch", "online": 1, "offline": 0, "total": 1},
        ]
        assert result.total_alerts == 5
        assert [(row.device_id, row.alert_count) for row in result.alerts_per_device] == [("r1", 3), ("r2", 0), ("s1", 1)]
        assert [(row.device_id, row.alert_count) for row in result.repeated_alert_devices] == [("r1", 3)]
        assert [(row.device_id, row.message) for row in result.latest_alerts] == [("s1", "switch alert"), ("r1", "tie winner")]
    engine.dispose()