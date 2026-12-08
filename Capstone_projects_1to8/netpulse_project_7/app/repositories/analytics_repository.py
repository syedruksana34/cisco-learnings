from datetime import timezone

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.db.models import AlertRow, DeviceRow
from app.models import (
    AnalyticsAlert,
    DeviceAlertCount,
    DeviceAnalyticsResponse,
    DeviceTypeAnalytics,
)


class AnalyticsRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_device_analytics(self) -> DeviceAnalyticsResponse:
        groups = self.session.execute(
            select(
                DeviceRow.device_type,
                func.count().label("total"),
                func.sum(case((DeviceRow.status == "online", 1), else_=0)).label("online"),
                func.sum(case((DeviceRow.status == "offline", 1), else_=0)).label("offline"),
            )
            .group_by(DeviceRow.device_type)
            .order_by(DeviceRow.device_type)
        ).all()
        device_types = [DeviceTypeAnalytics(**row._mapping) for row in groups]

        alert_count = func.count(AlertRow.id).label("alert_count")
        per_device = (
            select(DeviceRow.device_id, DeviceRow.name, alert_count)
            .outerjoin(AlertRow, DeviceRow.device_id == AlertRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .order_by(DeviceRow.device_id)
        )
        repeated = (
            select(DeviceRow.device_id, DeviceRow.name, alert_count)
            .join(AlertRow, DeviceRow.device_id == AlertRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .having(func.count(AlertRow.id) > 1)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.device_id)
        )

        newer = aliased(AlertRow)
        newer_alert = (
            select(newer.id)
            .where(
                and_(
                    newer.device_id == AlertRow.device_id,
                    or_(
                        newer.timestamp > AlertRow.timestamp,
                        and_(newer.timestamp == AlertRow.timestamp, newer.id > AlertRow.id),
                    ),
                )
            )
            .exists()
        )
        latest = self.session.execute(
            select(AlertRow.id, AlertRow.device_id, DeviceRow.name, AlertRow.message, AlertRow.timestamp)
            .join(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
            .where(~newer_alert)
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
            .limit(10)
        ).all()
        latest_alerts = []
        for row in latest:
            values = dict(row._mapping)
            if values["timestamp"].tzinfo is None:
                values["timestamp"] = values["timestamp"].replace(tzinfo=timezone.utc)
            latest_alerts.append(AnalyticsAlert(**values))

        return DeviceAnalyticsResponse(
            total_devices=sum(group.total for group in device_types),
            online_count=sum(group.online for group in device_types),
            offline_count=sum(group.offline for group in device_types),
            device_types=device_types,
            total_alerts=self.session.scalar(select(func.count()).select_from(AlertRow)) or 0,
            alerts_per_device=[DeviceAlertCount(**row._mapping) for row in self.session.execute(per_device)],
            repeated_alert_devices=[DeviceAlertCount(**row._mapping) for row in self.session.execute(repeated)],
            latest_alerts=latest_alerts,
        )