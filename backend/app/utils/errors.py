"""Domain exceptions for clean HTTP error translation."""

from typing import Any, Dict, Optional


class AppError(Exception):
    """Base application error with HTTP status and safe user-facing message."""

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        error_code: str = "INTERNAL_ERROR",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details or {}


class ValidationAppError(AppError):
    """Raised when uploaded file or request input is invalid."""

    def __init__(self, message: str, error_code: str = "VALIDATION_ERROR", status_code: int = 400) -> None:
        super().__init__(message=message, status_code=status_code, error_code=error_code)


class DocumentNotFoundError(AppError):
    """Raised when a document_id does not exist."""

    def __init__(self, document_id: str) -> None:
        super().__init__(
            message=f"Document '{document_id}' was not found.",
            status_code=404,
            error_code="DOCUMENT_NOT_FOUND",
        )


class DocumentNotReadyError(AppError):
    """Raised when a document is still processing or failed indexing."""

    def __init__(self, message: str, status_code: int = 409) -> None:
        super().__init__(message=message, status_code=status_code, error_code="DOCUMENT_NOT_READY")


class QuestionNotFoundError(AppError):
    """Raised when a requested question number does not exist in the document."""

    def __init__(self, question_number: int) -> None:
        super().__init__(
            message=f"Question number {question_number} was not found in the selected document.",
            status_code=404,
            error_code="QUESTION_NOT_FOUND",
            details={"question_number": question_number},
        )


class DatabaseUnavailableError(AppError):
    """Raised when MongoDB is not configured or unreachable."""

    def __init__(self, message: str = "MongoDB database is unavailable.") -> None:
        super().__init__(message=message, status_code=503, error_code="DATABASE_UNAVAILABLE")


class ExternalAIServiceError(AppError):
    """Raised when NVIDIA LLM or embedding/Qdrant service fails."""

    def __init__(
        self,
        message: str,
        status_code: int = 502,
        error_code: str = "AI_SERVICE_ERROR",
    ) -> None:
        super().__init__(message=message, status_code=status_code, error_code=error_code)


class HistoryNotFoundError(AppError):
    """Raised when a history interaction does not exist."""

    def __init__(self, interaction_id: str) -> None:
        super().__init__(
            message=f"History item '{interaction_id}' was not found.",
            status_code=404,
            error_code="HISTORY_NOT_FOUND",
        )
