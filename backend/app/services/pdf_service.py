"""Page-aware PDF loading and caching using the existing PyPDFLoader pipeline."""

from dataclasses import dataclass
import hashlib
import logging
from pathlib import Path
from typing import Dict, List

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document

from app.utils.errors import ValidationAppError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ExtractedPage:
    """Single PDF page with 1-based page_number and extracted text."""

    page_number: int
    text: str


@dataclass(frozen=True)
class ExtractedPdfContent:
    """Cached page-aware PDF extraction payload."""

    content_hash: str
    page_count: int
    pages: List[ExtractedPage]
    langchain_docs: List[Document]


class PdfExtractionService:
    """Loads PDFs via PyPDFLoader and caches parsed text by content hash."""

    def __init__(self) -> None:
        self._cache: Dict[str, ExtractedPdfContent] = {}

    @staticmethod
    def compute_sha256(content: bytes) -> str:
        return hashlib.sha256(content).hexdigest()

    def load_pdf(self, pdf_path: Path, content_hash: str | None = None) -> ExtractedPdfContent:
        """Load and validate a PDF file via PyPDFLoader, returning page-aware documents."""
        if not pdf_path.exists():
            raise ValidationAppError("PDF file not found on disk.", error_code="FILE_NOT_FOUND", status_code=404)

        if content_hash is None:
            content_hash = self.compute_sha256(pdf_path.read_bytes())

        if content_hash in self._cache:
            return self._cache[content_hash]

        try:
            loader = PyPDFLoader(str(pdf_path))
            raw_docs = loader.load()
        except Exception as exc:
            logger.warning("PyPDFLoader failed for %s: %s", pdf_path.name, type(exc).__name__)
            raise ValidationAppError(
                "The uploaded file could not be read as a valid PDF. It may be corrupted or encrypted.",
                error_code="CORRUPT_PDF",
                status_code=400,
            ) from exc

        if not raw_docs:
            raise ValidationAppError(
                "The PDF contains no readable pages.",
                error_code="EMPTY_PDF",
                status_code=400,
            )

        pages: List[ExtractedPage] = []
        non_empty_docs: List[Document] = []

        for idx, doc in enumerate(raw_docs):
            raw_page_idx = doc.metadata.get("page", idx)
            page_number = (raw_page_idx + 1) if isinstance(raw_page_idx, int) else (idx + 1)
            text = (doc.page_content or "").strip()
            pages.append(ExtractedPage(page_number=page_number, text=text))
            if text:
                enriched_meta = dict(doc.metadata)
                enriched_meta["page_number"] = page_number
                non_empty_docs.append(Document(page_content=doc.page_content, metadata=enriched_meta))

        if not non_empty_docs:
            raise ValidationAppError(
                "No extractable text was found in this PDF. Scanned image-only PDFs are not supported without OCR.",
                error_code="NO_EXTRACTABLE_TEXT",
                status_code=400,
            )

        extracted = ExtractedPdfContent(
            content_hash=content_hash,
            page_count=len(raw_docs),
            pages=pages,
            langchain_docs=non_empty_docs,
        )
        self._cache[content_hash] = extracted
        return extracted
