"""Endpoint di health check, utile per probe di readiness/liveness in enterprise deployment."""
from fastapi import APIRouter

from app.config import get_settings
from app.models.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Stato del servizio")
async def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        app_name=settings.APP_NAME,
        retrieval_mode=settings.RETRIEVAL_MODE.value,
        memory_mode=settings.MEMORY_MODE.value,
    )
