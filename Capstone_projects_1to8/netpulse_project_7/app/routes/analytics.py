from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.models import DeviceAnalyticsResponse
from app.repositories.analytics_repository import AnalyticsRepository


router = APIRouter()


@router.get("/analytics/devices", response_model=DeviceAnalyticsResponse)
def get_device_analytics(session: Session = Depends(get_session)) -> DeviceAnalyticsResponse:
    return AnalyticsRepository(session).get_device_analytics()