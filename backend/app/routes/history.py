"""Question-and-answer history endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.dependencies import AppServices, get_services
from app.schemas.history import ClearHistoryResponse, HistoryItem, HistoryListResponse

router = APIRouter(prefix="/api/history", tags=["History"])


@router.get("", response_model=HistoryListResponse)
def list_history(
    document_id: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    services: AppServices = Depends(get_services),
) -> HistoryListResponse:
    """Return recent saved Q&A interactions from MongoDB."""
    items = services.history_service.list_history(document_id=document_id, limit=limit)
    return HistoryListResponse(items=items, total=len(items))


@router.get("/{interaction_id}", response_model=HistoryItem)
def get_history_item(
    interaction_id: str,
    services: AppServices = Depends(get_services),
) -> HistoryItem:
    """Return a single saved interaction by ID."""
    return services.history_service.get_interaction(interaction_id)


@router.delete("/{interaction_id}")
def delete_history_item(
    interaction_id: str,
    services: AppServices = Depends(get_services),
) -> dict:
    """Delete a specific interaction from MongoDB."""
    services.history_service.delete_interaction(interaction_id)
    return {"deleted": True, "interaction_id": interaction_id}


@router.delete("", response_model=ClearHistoryResponse)
def clear_history(
    document_id: Optional[str] = Query(default=None),
    services: AppServices = Depends(get_services),
) -> ClearHistoryResponse:
    """Clear saved history (all or filtered by document_id)."""
    count = services.history_service.clear_history(document_id=document_id)
    return ClearHistoryResponse(
        deleted_count=count,
        message=f"Cleared {count} history item(s).",
    )
