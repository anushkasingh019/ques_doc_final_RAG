"""Abstract document storage interface with local filesystem implementation.

Designed so Amazon S3 (or another object store) can be swapped in without
changing PDF extraction, RAG indexing, or MongoDB persistence logic.
"""

from abc import ABC, abstractmethod
from pathlib import Path
import re
from typing import Optional

from app.utils.errors import ValidationAppError


_FILENAME_SAFE_RE = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(filename: str) -> str:
    """Return a safe basename without path traversal segments."""
    base = Path(filename).name
    cleaned = _FILENAME_SAFE_RE.sub("_", base).strip("._")
    if not cleaned:
        return "document.pdf"
    if not cleaned.lower().endswith(".pdf"):
        cleaned = f"{cleaned}.pdf"
    return cleaned[:120]


def validate_pdf_bytes(content: bytes, filename: str, max_bytes: int) -> None:
    """Validate uploaded PDF extension, size, non-emptiness, and PDF magic header."""
    if not filename or not filename.lower().endswith(".pdf"):
        raise ValidationAppError(
            "Only PDF files (.pdf) are supported.",
            error_code="INVALID_FILE_TYPE",
            status_code=400,
        )
    if not content:
        raise ValidationAppError(
            "The uploaded PDF file is empty.",
            error_code="EMPTY_FILE",
            status_code=400,
        )
    if len(content) > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise ValidationAppError(
            f"PDF file exceeds the maximum allowed size of {max_mb} MB.",
            error_code="FILE_TOO_LARGE",
            status_code=413,
        )
    if not content.lstrip().startswith(b"%PDF-"):
        raise ValidationAppError(
            "The uploaded file does not appear to be a valid PDF document.",
            error_code="INVALID_PDF_HEADER",
            status_code=400,
        )


class DocumentStorageBackend(ABC):
    """Storage abstraction for uploaded PDFs."""

    @abstractmethod
    def save(self, document_id: str, original_filename: str, content: bytes) -> str:
        """Persist bytes and return a storage key/URI."""

    @abstractmethod
    def get_local_path(self, storage_key: str) -> Path:
        """Resolve a local readable path for PDF parsing."""

    @abstractmethod
    def delete(self, storage_key: str) -> bool:
        """Delete stored file; return True if deleted or absent, False on error."""


class LocalDocumentStorage(DocumentStorageBackend):
    """Controlled local upload directory storage."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir.resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_safe(self, storage_key: str) -> Path:
        candidate = (self.base_dir / storage_key).resolve()
        if self.base_dir not in candidate.parents and candidate != self.base_dir:
            raise ValidationAppError("Invalid storage path.", error_code="INVALID_PATH", status_code=400)
        return candidate

    def save(self, document_id: str, original_filename: str, content: bytes) -> str:
        safe_name = sanitize_filename(original_filename)
        storage_key = f"{document_id}_{safe_name}"
        target = self._resolve_safe(storage_key)
        target.write_bytes(content)
        return storage_key

    def get_local_path(self, storage_key: str) -> Path:
        target = self._resolve_safe(storage_key)
        if not target.exists() or not target.is_file():
            raise ValidationAppError(
                "Stored PDF file is missing from disk.",
                error_code="MISSING_STORED_FILE",
                status_code=404,
            )
        return target

    def delete(self, storage_key: str) -> bool:
        if not storage_key:
            return True
        try:
            target = self._resolve_safe(storage_key)
            if target.exists():
                target.unlink()
            return True
        except OSError:
            return False
