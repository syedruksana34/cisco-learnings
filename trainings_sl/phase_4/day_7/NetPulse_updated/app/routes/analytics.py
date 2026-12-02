from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
import structlog

from app.db.database import get_session
from app.models import DeviceAnalytics
from app.repositories.sqlalchemy_analytics_repository import (
    SQLAlchemyAnalyticsRepository,
)

router = APIRouter()
logger = structlog.get_logger("netpulse.routes.analytics")


@router.get("/analytics/devices", response_model=DeviceAnalytics)
def get_device_analytics(
    session: Session = Depends(get_session, scope="function"),
) -> DeviceAnalytics:
    logger.info("device_analytics_requested")
    return SQLAlchemyAnalyticsRepository(session).get_device_analytics()
