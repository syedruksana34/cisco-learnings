from fastapi import APIRouter, Depends, status

from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceSummaryResponse,
    StatusUpdate,
)
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.probe import simulate_device_probe
from app.services.device_service import (
    DeviceService,
)


router = APIRouter()
repository = InMemoryDeviceRepository()
service = DeviceService(repository)


def get_device_service() -> DeviceService:
    return service


@router.post(
    "/devices",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "Device ID already exists"}},
)
def register_device(
    device: DeviceCreate, device_service: DeviceService = Depends(get_device_service)
) -> DeviceResponse:
    return device_service.register(device)


@router.get("/devices", response_model=list[DeviceResponse])
def list_devices(device_service: DeviceService = Depends(get_device_service)) -> list[DeviceResponse]:
    return device_service.list()


@router.get("/devices/summary", response_model=DeviceSummaryResponse)
def get_device_summary(
    device_service: DeviceService = Depends(get_device_service),
) -> DeviceSummaryResponse:
    return device_service.get_device_summary()


@router.get("/devices/{device_id}/probe")
async def probe_device(
    device_id: str, device_service: DeviceService = Depends(get_device_service)
) -> dict[str, str | bool]:
    device_service.get(device_id)
    return await simulate_device_probe(device_id)


@router.get(
    "/devices/{device_id}",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
)
def get_device(
    device_id: str, device_service: DeviceService = Depends(get_device_service)
) -> DeviceResponse:
    return device_service.get(device_id)


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
)
def update_device_status(
    device_id: str,
    update: StatusUpdate,
    device_service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
    return device_service.update_status(device_id, update.status)


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts(device_service: DeviceService = Depends(get_device_service)) -> list[AlertResponse]:
    return device_service.list_alerts()