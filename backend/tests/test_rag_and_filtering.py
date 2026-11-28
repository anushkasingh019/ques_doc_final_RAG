"""Tests for RAG pipeline, Qdrant document-id filtering, and error mapping."""

from pathlib import Path

from langchain_core.documents import Document
from langchain_core.language_models.fake_chat_models import FakeListChatModel
import pytest

from app.config import Settings
from app.services.pdf_service import ExtractedPage, ExtractedPdfContent
from app.services.rag_service import RagService
from app.utils.errors import ExternalAIServiceError
from tests.conftest import DeterministicFakeEmbeddings


def _make_extracted(doc_name: str, text: str, page: int = 1) -> ExtractedPdfContent:
    return ExtractedPdfContent(
        content_hash=f"hash-{doc_name}",
        page_count=1,
        pages=[ExtractedPage(page_number=page, text=text)],
        langchain_docs=[
            Document(page_content=text, metadata={"page": page - 1, "page_number": page, "source": doc_name})
        ],
    )


def test_qdrant_retrieval_strictly_isolates_documents(tmp_path: Path) -> None:
    settings = Settings(
        nvidia_api_key="nvapi-test-placeholder-key",
        upload_dir=str(tmp_path),
        chunk_size=600,
        chunk_overlap=80,
        retrieval_k=3,
    )
    rag = RagService(
        settings=settings,
        embeddings=DeterministicFakeEmbeddings(),
        llm_factory=lambda: FakeListChatModel(responses=["Grounded answer."]),
    )

    rag.index_document(
        document_id="doc-alpha",
        document_filename="alpha.pdf",
        extracted_pdf=_make_extracted("alpha.pdf", "Probability measures likelihood of events."),
    )
    rag.index_document(
        document_id="doc-beta",
        document_filename="beta.pdf",
        extracted_pdf=_make_extracted("beta.pdf", "Quantum computing uses qubits and superposition."),
    )

    # Querying doc-alpha for quantum computing must never leak doc-beta chunks
    chunks_alpha = rag.retrieve_relevant_chunks(document_id="doc-alpha", query="quantum qubits")
    assert len(chunks_alpha) == 1
    assert chunks_alpha[0][0].metadata["document_id"] == "doc-alpha"
    assert "Probability" in chunks_alpha[0][0].page_content

    # Deleting doc-alpha vectors preserves doc-beta
    assert rag.delete_document_vectors("doc-alpha") is True
    assert rag.is_document_indexed("doc-alpha") is False
    assert rag.is_document_indexed("doc-beta") is True


def test_rag_raises_clear_error_when_nvidia_key_missing(tmp_path: Path) -> None:
    settings = Settings(
        nvidia_api_key="",
        upload_dir=str(tmp_path),
    )
    rag = RagService(settings=settings, embeddings=DeterministicFakeEmbeddings())
    rag.index_document(
        document_id="doc-1",
        document_filename="stats.pdf",
        extracted_pdf=_make_extracted("stats.pdf", "Variance is the expectation of squared deviation."),
    )

    with pytest.raises(ExternalAIServiceError) as exc_info:
        rag.answer_question("doc-1", "stats.pdf", "What is variance?")

    assert exc_info.value.error_code == "NVIDIA_KEY_MISSING"
    assert exc_info.value.status_code == 503
