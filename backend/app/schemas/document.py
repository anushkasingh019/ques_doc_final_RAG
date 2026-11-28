"""Pydantic schemas for PDF document metadata and responses."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class DocumentRecord(BaseModel):
    """Document metadata model stored in MongoDB and returned by API."""

    document_id: str
    original_filename: str
    file_size: int
    content_hash: str
    storage_key: str
    upload_timestamp: datetime
    processing_status: str  # pending | processing | ready | failed
    indexing_status: str  # pending | indexing | indexed | failed
    page_count: int = 0
    chunk_count: int = 0
    error_message: Optional[str] = None
    owner_id: Optional[str] = None


class DocumentListResponse(BaseModel):
    """Response for listing documents."""

    documents: List[DocumentRecord]
    total: int


class DocumentUploadResponse(BaseModel):
    """Response returned after uploading and indexing a PDF."""

    document: DocumentRecord
    reused_existing: bool = False
    message: str


class DocumentDeleteResponse(BaseModel):
    """Response returned after deleting a document."""

    document_id: str
    deleted_from_db: bool
    deleted_from_storage: bool
    deleted_from_vectors: bool
    partial_failure: bool = False
    message: str
