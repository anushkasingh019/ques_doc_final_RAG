"""Document lifecycle service coordinating storage, PDF parsing, Qdrant, and MongoDB."""

from datetime import datetime, timezone
import logging
from pathlib import Path
from typing import List, Optional
import uuid

from pymongo.errors import PyMongoError

from app.config import Settings
from app.database import MongoDatabaseManager
from app.schemas.document import DocumentDeleteResponse, DocumentRecord, DocumentUploadResponse
from app.services.pdf_service import ExtractedPdfContent, PdfExtractionService
from app.services.rag_service import RagService
from app.utils.errors import (
    DatabaseUnavailableError,
    DocumentNotFoundError,
    DocumentNotReadyError,
    ValidationAppError,
)
from app.utils.storage import DocumentStorageBackend, validate_pdf_bytes

logger = logging.getLogger(__name__)


class DocumentService:
    """Manages PDF upload, deduplication, indexing, listing, and deletion."""

    def __init__(
        self,
        settings: Settings,
        db_manager: MongoDatabaseManager,
        storage: DocumentStorageBackend,
        pdf_service: PdfExtractionService,
        rag_service: RagService,
    ) -> None:
        self._settings = settings
        self._db = db_manager
        self._storage = storage
        self._pdf_service = pdf_service
        self._rag_service = rag_service

    @staticmethod
    def _doc_from_mongo(raw: dict) -> DocumentRecord:
        cleaned = {k: v for k, v in raw.items() if k != "_id"}
        return DocumentRecord(**cleaned)

    def upload_and_index(self, filename: str, content: bytes) -> DocumentUploadResponse:
        """Validate PDF, persist record to MongoDB, extract text, and index vectors in Qdrant."""
        validate_pdf_bytes(content, filename, self._settings.max_upload_size_bytes)
        content_hash = self._pdf_service.compute_sha256(content)

        # Ensure MongoDB is reachable before creating storage artifacts
        docs_col = self._db.documents_collection
        try:
            existing_raw = docs_col.find_one({"content_hash": content_hash, "processing_status": "ready"})
        except PyMongoError as exc:
            logger.warning("MongoDB lookup failed during upload: %s", type(exc).__name__)
            raise DatabaseUnavailableError("Failed to query MongoDB for existing documents.") from exc

        if existing_raw:
            existing_record = self._doc_from_mongo(existing_raw)
            # Ensure vectors exist in current Qdrant instance (e.g., if :memory: restarted)
            if not self._rag_service.is_document_indexed(existing_record.document_id):
                try:
                    local_path = self._storage.get_local_path(existing_record.storage_key)
                    extracted = self._pdf_service.load_pdf(local_path, content_hash=content_hash)
                    self._rag_service.index_document(
                        document_id=existing_record.document_id,
                        document_filename=existing_record.original_filename,
                        extracted_pdf=extracted,
                    )
                except ValidationAppError:
                    # Stored file was missing on disk; re-save bytes safely
                    self._storage.save(existing_record.document_id, filename, content)
                    local_path = self._storage.get_local_path(existing_record.storage_key)
                    extracted = self._pdf_service.load_pdf(local_path, content_hash=content_hash)
                    self._rag_service.index_document(
                        document_id=existing_record.document_id,
                        document_filename=existing_record.original_filename,
                        extracted_pdf=extracted,
                    )
            return DocumentUploadResponse(
                document=existing_record,
                reused_existing=True,
                message=f"'{existing_record.original_filename}' is already indexed and ready for questions.",
            )

        document_id = str(uuid.uuid4())
        storage_key = self._storage.save(document_id=document_id, original_filename=filename, content=content)
        now = datetime.now(timezone.utc)

        initial_record = DocumentRecord(
            document_id=document_id,
            original_filename=Path(filename).name,
            file_size=len(content),
            content_hash=content_hash,
            storage_key=storage_key,
            upload_timestamp=now,
            processing_status="processing",
            indexing_status="indexing",
            page_count=0,
            chunk_count=0,
        )

        try:
            docs_col.insert_one(initial_record.model_dump())
        except PyMongoError as exc:
            self._storage.delete(storage_key)
            logger.warning("MongoDB insert failed during upload: %s", type(exc).__name__)
            raise DatabaseUnavailableError("Failed to save document metadata to MongoDB.") from exc

        try:
            local_path = self._storage.get_local_path(storage_key)
            extracted = self._pdf_service.load_pdf(local_path, content_hash=content_hash)
            chunk_count = self._rag_service.index_document(
                document_id=document_id,
                document_filename=initial_record.original_filename,
                extracted_pdf=extracted,
            )
            updated_fields = {
                "processing_status": "ready",
                "indexing_status": "indexed",
                "page_count": extracted.page_count,
                "chunk_count": chunk_count,
                "error_message": None,
            }
            docs_col.update_one({"document_id": document_id}, {"$set": updated_fields})
            ready_record = initial_record.model_copy(update=updated_fields)
            return DocumentUploadResponse(
                document=ready_record,
                reused_existing=False,
                message=f"Processed {extracted.page_count} page(s) and indexed {chunk_count} chunks.",
            )
        except Exception as exc:
            err_msg = getattr(exc, "message", str(exc))
            try:
                docs_col.update_one(
                    {"document_id": document_id},
                    {
                        "$set": {
                            "processing_status": "failed",
                            "indexing_status": "failed",
                            "error_message": err_msg[:500],
                        }
                    },
                )
            except PyMongoError:
                pass
            raise

    def list_documents(self) -> List[DocumentRecord]:
        try:
            cursor = self._db.documents_collection.find().sort("upload_timestamp", -1)
            return [self._doc_from_mongo(item) for item in cursor]
        except PyMongoError as exc:
            logger.warning("MongoDB list_documents failed: %s", type(exc).__name__)
            raise DatabaseUnavailableError("Failed to load documents from MongoDB.") from exc

    def get_document(self, document_id: str) -> DocumentRecord:
        try:
            raw = self._db.documents_collection.find_one({"document_id": document_id})
        except PyMongoError as exc:
            logger.warning("MongoDB get_document failed: %s", type(exc).__name__)
            raise DatabaseUnavailableError("Failed to fetch document metadata from MongoDB.") from exc

        if not raw:
            raise DocumentNotFoundError(document_id)
        return self._doc_from_mongo(raw)

    def load_extracted_and_ensure_indexed(self, document_id: str) -> tuple[DocumentRecord, ExtractedPdfContent]:
        """Verify document is ready, extract cached pages, and lazily re-index if Qdrant restarted."""
        doc = self.get_document(document_id)
        if doc.processing_status == "processing":
            raise DocumentNotReadyError("Document is still being processed. Please wait a moment.")
        if doc.processing_status != "ready":
            raise DocumentNotReadyError(
                doc.error_message or "Document failed processing and cannot be queried.",
                status_code=400,
            )

        local_path = self._storage.get_local_path(doc.storage_key)
        extracted = self._pdf_service.load_pdf(local_path, content_hash=doc.content_hash)

        if not self._rag_service.is_document_indexed(document_id):
            logger.info("Re-indexing document %s into Qdrant.", document_id)
            self._rag_service.index_document(
                document_id=document_id,
                document_filename=doc.original_filename,
                extracted_pdf=extracted,
            )
        return doc, extracted

    def delete_document(self, document_id: str) -> DocumentDeleteResponse:
        """Delete document metadata, local PDF file, and Qdrant vectors safely."""
        doc = self.get_document(document_id)

        deleted_from_vectors = self._rag_service.delete_document_vectors(document_id)
        deleted_from_storage = self._storage.delete(doc.storage_key)

        deleted_from_db = False
        try:
            res = self._db.documents_collection.delete_one({"document_id": document_id})
            deleted_from_db = res.deleted_count > 0
        except PyMongoError as exc:
            logger.warning("MongoDB deletion failed for %s: %s", document_id, type(exc).__name__)
            deleted_from_db = False

        partial_failure = not (deleted_from_db and deleted_from_storage and deleted_from_vectors)
        if partial_failure:
            msg = "Document deletion completed with partial errors."
        else:
            msg = f"Deleted '{doc.original_filename}' and its indexed vectors."

        return DocumentDeleteResponse(
            document_id=document_id,
            deleted_from_db=deleted_from_db,
            deleted_from_storage=deleted_from_storage,
            deleted_from_vectors=deleted_from_vectors,
            partial_failure=partial_failure,
            message=msg,
        )
