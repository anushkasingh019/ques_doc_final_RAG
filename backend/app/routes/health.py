"""Health check endpoint."""

from fastapi import APIRouter, Depends

from app.dependencies import AppServices, get_services
from app.schemas.common import DependencyStatus, HealthResponse

router = APIRouter(prefix="/api", tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def health_check(services: AppServices = Depends(get_services)) -> HealthResponse:
    """Return backend health and dependency readiness without exposing secrets."""
    mongo_ok, mongo_err = services.db_manager.check_health()
    qdrant_ok, embeddings_ok = services.rag_service.check_ready()
    nvidia_ok = services.settings.has_nvidia_api_key

    overall = "ok" if (mongo_ok and qdrant_ok and nvidia_ok) else "degraded"
    return HealthResponse(
        status=overall,
        app_name=services.settings.app_name,
        version=services.settings.app_version,
        dependencies=DependencyStatus(
            nvidia_configured=nvidia_ok,
            nvidia_model=services.settings.nvidia_model,
            mongodb_configured=services.settings.has_mongodb_uri,
            mongodb_connected=mongo_ok,
            mongodb_error=mongo_err,
            qdrant_ready=qdrant_ok,
            embeddings_ready=embeddings_ok,
        ),
    )
