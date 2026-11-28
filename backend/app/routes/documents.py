"""Document upload, listing, inspection, and deletion routes."""

from fastapi import APIRouter, Depends, File, UploadFile, status
from starlette.concurrency import run_in_threadpool

from app.dependencies import AppServices, get_services
from app.schemas.document import (
    DocumentDeleteResponse,
    DocumentListResponse,
    DocumentRecord,
    DocumentUploadResponse,
)

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    services: AppServices = Depends(get_services),
) -> DocumentUploadResponse:
    """Accept a PDF upload, validate it, save metadata to MongoDB, and index in Qdrant."""
    content = await file.read()
    filename = file.filename or "document.pdf"
    return await run_in_threadpool(services.document_service.upload_and_index, filename, content)


@router.get("", response_model=DocumentListResponse)
def list_documents(services: AppServices = Depends(get_services)) -> DocumentListResponse:
    """List uploaded documents sorted by most recent upload."""
    docs = services.document_service.list_documents()
    return DocumentListResponse(documents=docs, total=len(docs))


@router.get("/{document_id}", response_model=DocumentRecord)
def get_document(document_id: str, services: AppServices = Depends(get_services)) -> DocumentRecord:
    """Return metadata for a specific document."""
    return services.document_service.get_document(document_id)


@router.delete("/{document_id}", response_model=DocumentDeleteResponse)
def delete_document(document_id: str, services: AppServices = Depends(get_services)) -> DocumentDeleteResponse:
    """Delete a document from MongoDB, local storage, and Qdrant vectors."""
    return services.document_service.delete_document(document_id)
