"""Shared Pydantic schemas for API responses."""

from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    """Consistent JSON error payload returned by the API."""

    error: str
    error_code: str
    details: Dict[str, Any] = Field(default_factory=dict)


class DependencyStatus(BaseModel):
    """Dependency readiness indicators without exposing secrets."""

    nvidia_configured: bool
    nvidia_model: str
    mongodb_configured: bool
    mongodb_connected: bool
    mongodb_error: Optional[str] = None
    qdrant_ready: bool
    embeddings_ready: bool


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    app_name: str
    version: str
    dependencies: DependencyStatus
