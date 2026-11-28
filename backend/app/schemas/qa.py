"""Pydantic schemas for Q&A requests, source citations, and responses."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class SourceReference(BaseModel):
    """Retrieved document chunk reference."""

    document_id: str
    document_filename: str
    page_number: Optional[int] = None
    chunk_index: Optional[int] = None
    excerpt: str
    score: Optional[float] = None


class AskQuestionRequest(BaseModel):
    """Free-text question request."""

    document_id: str = Field(..., min_length=1, max_length=128)
    question: str = Field(..., min_length=1, max_length=4000)

    @field_validator("question")
    @classmethod
    def validate_question_not_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Question cannot be empty.")
        return stripped


class AskByNumberRequest(BaseModel):
    """Question-number-based request."""

    document_id: str = Field(..., min_length=1, max_length=128)
    question_number: int = Field(..., ge=1, le=10000)
    confirmed_candidate_index: Optional[int] = Field(default=None, ge=0)


class QuestionCandidate(BaseModel):
    """Extracted numbered question candidate from a PDF."""

    candidate_index: int
    question_number: int
    marker: str
    question_text: str
    page_number: Optional[int] = None


class AskResponse(BaseModel):
    """Unified response for free-text and numbered-question endpoints."""

    status: Literal["answered", "ambiguous"] = "answered"
    interaction_id: Optional[str] = None
    document_id: str
    document_filename: str
    question_mode: Literal["free_text", "question_number"]
    requested_question_number: Optional[int] = None
    detected_question_text: Optional[str] = None
    user_question: str
    answer: Optional[str] = None
    sources: List[SourceReference] = Field(default_factory=list)
    candidates: List[QuestionCandidate] = Field(default_factory=list)
    message: Optional[str] = None
    model_name: Optional[str] = None
    history_saved: bool = False
