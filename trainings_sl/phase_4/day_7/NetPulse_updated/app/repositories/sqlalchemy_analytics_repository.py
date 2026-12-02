from datetime import timezone

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import (
    DeviceAlertCount,
    DeviceAnalytics,
    DeviceType,
    DeviceTypeAnalytics,
    LatestAlertAnalytics,
)

_DEVICE_TYPES: tuple[DeviceType, ...] = ("router", "switch", "server")
_DEVICE_STATUSES = ("online", "offline")
_LATEST_ALERT_LIMIT = 10


class SQLAlchemyAnalyticsRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_device_analytics(self) -> DeviceAnalytics:
        grouped_devices = self.session.execute(
            select(
                DeviceRow.device_type,
                DeviceRow.status,
                func.count(DeviceRow.device_id),
            )
            .where(
                and_(
                    or_(
                        DeviceRow.status == "online",
                        DeviceRow.status == "offline",
                    ),
                    or_(
                        DeviceRow.device_type == "router",
                        DeviceRow.device_type == "switch",
                        DeviceRow.device_type == "server",
                    ),
                )
            )
            .group_by(DeviceRow.device_type, DeviceRow.status)
        ).all()
        grouped_counts = {
            (device_type, device_status): count
            for device_type, device_status, count in grouped_devices
        }
        type_counts = [
            DeviceTypeAnalytics(
                device_type=device_type,
                total_count=sum(
                    grouped_counts.get((device_type, device_status), 0)
                    for device_status in _DEVICE_STATUSES
                ),
                online_count=grouped_counts.get((device_type, "online"), 0),
                offline_count=grouped_counts.get((device_type, "offline"), 0),
            )
            for device_type in _DEVICE_TYPES
        ]
        total_devices = self.session.scalar(
            select(func.count()).select_from(DeviceRow)
        ) or 0
        online_devices = sum(item.online_count for item in type_counts)
        offline_devices = sum(item.offline_count for item in type_counts)

        device_alert_join = and_(
            DeviceRow.device_id == AlertRow.device_id,
            or_(
                DeviceRow.status == "online",
                DeviceRow.status == "offline",
            ),
        )
        alert_counts = self.session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                func.count(AlertRow.id).label("alert_count"),
            )
            .select_from(DeviceRow)
            .outerjoin(AlertRow, device_alert_join)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .order_by(DeviceRow.device_id)
        ).all()
        repeated_alert_devices = self.session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                func.count(AlertRow.id).label("alert_count"),
            )
            .select_from(DeviceRow)
            .join(AlertRow, device_alert_join)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .having(func.count(AlertRow.id) > 1)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.device_id)
        ).all()
        latest_alerts = self._latest_alerts()
        total_alerts = self.session.scalar(
            select(func.count(AlertRow.id))
        ) or 0

        return DeviceAnalytics(
            total_devices=total_devices,
            online_devices=online_devices,
            offline_devices=offline_devices,
            device_type_counts=type_counts,
            total_alerts=total_alerts,
            alert_counts_per_device=[
                DeviceAlertCount(
                    device_id=device_id,
                    device_name=name,
                    alert_count=alert_count,
                )
                for device_id, name, alert_count in alert_counts
            ],
            repeated_alert_devices=[
                DeviceAlertCount(
                    device_id=device_id,
                    device_name=name,
                    alert_count=alert_count,
                )
                for device_id, name, alert_count in repeated_alert_devices
            ],
            latest_alerts=latest_alerts,
        )

    def _latest_alerts(self) -> list[LatestAlertAnalytics]:
        ranked_alerts = (
            select(
                AlertRow.id.label("alert_id"),
                func.row_number()
                .over(
                    partition_by=AlertRow.device_id,
                    order_by=(AlertRow.timestamp.desc(), AlertRow.id.desc()),
                )
                .label("alert_rank"),
            )
            .subquery()
        )
        rows = self.session.execute(
            select(
                AlertRow.id,
                AlertRow.device_id,
                DeviceRow.name,
                AlertRow.message,
                AlertRow.timestamp,
            )
            .join(ranked_alerts, ranked_alerts.c.alert_id == AlertRow.id)
            .outerjoin(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
            .where(ranked_alerts.c.alert_rank == 1)
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
            .limit(_LATEST_ALERT_LIMIT)
        ).all()
        results = []
        for alert_id, device_id, device_name, message, timestamp in rows:
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            results.append(
                LatestAlertAnalytics(
                    id=alert_id,
                    device_id=device_id,
                    device_name=device_name,
                    message=message,
                    timestamp=timestamp,
                )
            )
        return results
