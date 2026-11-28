"""Application service container and FastAPI dependency providers."""

from dataclasses import dataclass
from typing import Optional

from fastapi import Request

from app.config import Settings, get_settings
from app.database import MongoDatabaseManager, get_db_manager
from app.services.document_service import DocumentService
from app.services.history_service import HistoryService
from app.services.pdf_service import PdfExtractionService
from app.services.question_number_service import QuestionNumberService
from app.services.rag_service import RagService
from app.utils.storage import DocumentStorageBackend, LocalDocumentStorage


@dataclass
class AppServices:
    """Container holding shared singleton services for the FastAPI app."""

    settings: Settings
    db_manager: MongoDatabaseManager
    storage: DocumentStorageBackend
    pdf_service: PdfExtractionService
    question_service: QuestionNumberService
    rag_service: RagService
    document_service: DocumentService
    history_service: HistoryService


def build_services(
    settings: Optional[Settings] = None,
    db_manager: Optional[MongoDatabaseManager] = None,
    storage: Optional[DocumentStorageBackend] = None,
    rag_service: Optional[RagService] = None,
) -> AppServices:
    """Create wired service container (supports overrides for testing)."""
    cfg = settings or get_settings()
    db = db_manager or get_db_manager()
    store = storage or LocalDocumentStorage(cfg.resolved_upload_dir)
    pdf_svc = PdfExtractionService()
    q_svc = QuestionNumberService()
    rag_svc = rag_service or RagService(settings=cfg)
    doc_svc = DocumentService(
        settings=cfg,
        db_manager=db,
        storage=store,
        pdf_service=pdf_svc,
        rag_service=rag_svc,
    )
    hist_svc = HistoryService(db_manager=db)
    return AppServices(
        settings=cfg,
        db_manager=db,
        storage=store,
        pdf_service=pdf_svc,
        question_service=q_svc,
        rag_service=rag_svc,
        document_service=doc_svc,
        history_service=hist_svc,
    )


def get_services(request: Request) -> AppServices:
    """Retrieve AppServices attached to FastAPI app.state."""
    return request.app.state.services
