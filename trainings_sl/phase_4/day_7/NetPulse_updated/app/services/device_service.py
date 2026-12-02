from __future__ import annotations

import structlog

from app.events import create_offline_alert
from app.logging_config import safe_device_id
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummary,
    DeviceType,
)
from app.repositories.contracts import DeviceRepository

logger = structlog.get_logger("netpulse.services.device_service")
DEFAULT_PAGE_SIZE = 50


class DeviceAlreadyExistsError(Exception):
    pass


class DeviceNotFoundError(Exception):
    pass


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self.repository = repository

    def register(self, device: DeviceCreate) -> DeviceResponse:
        if self.repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(device.device_id)
        saved_device = self.repository.add_device(device)
        logger.info(
            "device_registered",
            device_id=safe_device_id(saved_device.device_id),
        )
        return saved_device

    def list(
        self,
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[DeviceResponse]:
        devices = self.repository.list_devices()
        if status is not None:
            devices = [device for device in devices if device.status == status]
        if device_type is not None:
            devices = [device for device in devices if device.device_type == device_type]
        if search is not None:
            term = search.casefold()
            devices = [
                device for device in devices
                if term in device.name.casefold()
                or term in device.device_id.casefold()
                or term in device.ip_address.casefold()
            ]
        devices.sort(key=lambda device: device.device_id)
        if offset is not None and limit is None:
            limit = DEFAULT_PAGE_SIZE
        start = offset or 0
        return devices[start:] if limit is None else devices[start:start + limit]

    def get_device_summary(self) -> DeviceSummary:
        devices = self.repository.list_devices()
        statuses = [device.status for device in devices]
        status_counts = {
            status: statuses.count(status) for status in {"online", "offline"}
        }
        device_types = sorted({device.device_type for device in devices})
        return DeviceSummary(
            total_devices=len(devices),
            online_count=status_counts["online"],
            offline_count=status_counts["offline"],
            device_types=device_types,
        )

    def get(self, device_id: str) -> DeviceResponse:
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(
        self, device_id: str, status: DeviceStatus
    ) -> DeviceResponse:
        device = self.get(device_id)
        updated_device = self.repository.update_status(device_id, status)
        if updated_device is None:
            raise DeviceNotFoundError(device_id)

        if device.status != status:
            logger.info(
                "device_status_changed",
                device_id=safe_device_id(device_id),
                old_status=device.status,
                new_status=status,
            )

        if device.status == "online" and status == "offline":
            create_offline_alert(self.repository, device_id)

        return updated_device

    def list_alerts(self) -> list[AlertResponse]:
        return self.repository.list_alerts()