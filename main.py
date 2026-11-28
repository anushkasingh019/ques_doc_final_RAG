"""Preserved CLI entrypoint for local RAG querying against document_loader/STATS.pdf.

Uses the shared DocuMind AI backend services while maintaining the original
PyPDFLoader -> RecursiveCharacterTextSplitter(600, 80) -> FastEmbedEmbeddings ->
Qdrant(:memory:) -> ChatNVIDIA(nvidia/nemotron-3.5-lightning-30b-a3b) pipeline.
"""

from pathlib import Path
import sys
import warnings

warnings.filterwarnings("ignore")

PROJECT_ROOT = Path(__file__).resolve().parent
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings  # noqa: E402
from app.services.pdf_service import PdfExtractionService  # noqa: E402
from app.services.rag_service import RagService  # noqa: E402


def query_rag(question: str, pdf_path: Path | None = None) -> str:
    """Load STATS.pdf, index chunks in in-memory Qdrant, and answer a question via NVIDIA LLM."""
    settings = get_settings()
    target_pdf = pdf_path or (PROJECT_ROOT / "document_loader" / "STATS.pdf")

    if not target_pdf.exists():
        raise FileNotFoundError(
            f"PDF not found at '{target_pdf}'. Place STATS.pdf inside document_loader/ or use the web UI to upload a PDF."
        )

    pdf_service = PdfExtractionService()
    rag_service = RagService(settings=settings)

    print(f"Loading document from: {target_pdf}")
    extracted = pdf_service.load_pdf(target_pdf)
    print(f"Loaded {extracted.page_count} document pages.")

    chunk_count = rag_service.index_document(
        document_id="cli-default-document",
        document_filename=target_pdf.name,
        extracted_pdf=extracted,
    )
    print(f"Created and indexed {chunk_count} text chunks in Qdrant.")

    print("\n" + "=" * 60)
    print(f"Query: {question}")
    print("=" * 60)

    answer, sources = rag_service.answer_question(
        document_id="cli-default-document",
        document_filename=target_pdf.name,
        question=question,
    )

    print(f"\nRetrieved {len(sources)} relevant context chunk(s):")
    for idx, src in enumerate(sources, start=1):
        print(f" [{idx}] (Page {src.page_number}): {src.excerpt[:150]}...")

    print("\nAnswer:")
    print(answer)
    print("=" * 60)
    return answer


if __name__ == "__main__":
    test_question = (
        "What are the normal equations for fitting a straight line using the principle of least squares?"
    )
    query_rag(test_question)
