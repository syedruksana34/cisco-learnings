from __future__ import annotations

import structlog

from app.events import create_offline_alert
from app.logging_config import safe_device_id
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummaryResponse,
    DeviceType,
)
from app.repositories.contracts import DeviceRepository


logger = structlog.get_logger(__name__)
DEFAULT_PAGE_SIZE = 20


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
        registered = self.repository.add_device(DeviceResponse(**device.model_dump()))
        logger.info("device_registered", device_id=safe_device_id(device.device_id))
        return registered

    def list(
        self,
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[DeviceResponse]:
        devices = sorted(self.repository.list_devices(), key=lambda device: device.device_id)
        if status is not None:
            devices = [device for device in devices if device.status == status]
        if device_type is not None:
            devices = [device for device in devices if device.device_type == device_type]
        if search:
            query = search.casefold()
            devices = [
                device
                for device in devices
                if query in device.device_id.casefold()
                or query in device.name.casefold()
                or query in str(device.ip_address).casefold()
            ]

        if limit is None and offset is None:
            return devices
        effective_limit = DEFAULT_PAGE_SIZE if limit is None else limit
        effective_offset = 0 if offset is None else offset
        return devices[effective_offset : effective_offset + effective_limit]

    def get_device_summary(self) -> DeviceSummaryResponse:
        devices = self.repository.list_devices()
        status_counts = {"online": 0, "offline": 0}
        device_types: set[str] = set()
        for device in devices:
            status_counts[device.status] += 1
            device_types.add(device.device_type)
        return DeviceSummaryResponse(
            total_devices=len(devices),
            online_count=status_counts["online"],
            offline_count=status_counts["offline"],
            device_types=sorted(device_types),
        )

    def get(self, device_id: str) -> DeviceResponse:
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        previous = self.get(device_id)
        updated = self.repository.update_status(device_id, status)
        if updated is None:
            raise DeviceNotFoundError(device_id)
        logger.info(
            "device_status_changed",
            device_id=safe_device_id(device_id),
            previous_status=previous.status,
            status=updated.status,
        )
        if previous.status == "online" and updated.status == "offline":
            create_offline_alert(self.repository, device_id)
        return updated

    def list_alerts(self) -> list[AlertResponse]:
        return self.repository.list_alerts()