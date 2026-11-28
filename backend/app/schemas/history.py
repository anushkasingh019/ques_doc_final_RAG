"""Pydantic schemas for persisted Q&A history."""

from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field

from app.schemas.qa import SourceReference


class HistoryItem(BaseModel):
    """Saved question-and-answer interaction."""

    interaction_id: str
    document_id: str
    document_filename: str
    question_mode: Literal["free_text", "question_number"]
    requested_question_number: Optional[int] = None
    detected_question_text: Optional[str] = None
    user_question: str
    generated_answer: str
    sources: List[SourceReference] = Field(default_factory=list)
    created_at: datetime
    model_name: Optional[str] = None
    owner_id: Optional[str] = None


class HistoryListResponse(BaseModel):
    """Response for listing saved interactions."""

    items: List[HistoryItem]
    total: int


class ClearHistoryResponse(BaseModel):
    """Response for clearing history."""

    deleted_count: int
    message: str
