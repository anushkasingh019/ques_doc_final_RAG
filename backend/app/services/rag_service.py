"""RAG indexing and retrieval service preserving the original main.py pipeline."""

import logging
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from langchain_community.embeddings.fastembed import FastEmbedEmbeddings
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_nvidia_ai_endpoints import ChatNVIDIA
from langchain_qdrant import QdrantVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, FieldCondition, Filter, FilterSelector, MatchValue, VectorParams

from app.config import Settings
from app.schemas.qa import SourceReference
from app.services.pdf_service import ExtractedPdfContent
from app.utils.errors import ExternalAIServiceError

logger = logging.getLogger(__name__)

_EMBEDDING_DIMENSION = 384

_SYSTEM_PROMPT = (
    "You are a document-grounded academic assistant. Answer the user's question using the supplied document context. "
    "For numbered-question requests, use the exact question extracted from the document. "
    "Provide a clear, accurate, well-structured explanation suitable for academic study. "
    "Do not invent document facts, quotations, page numbers, or source references. "
    "If the supplied context does not support a reliable answer, explicitly state that the document does not provide sufficient information. "
    "Distinguish information taken directly from the document from any optional general explanation.\n\n"
    "Context:\n{context}"
)


class RagService:
    """Encapsulates chunking, FastEmbed embeddings, Qdrant indexing, and ChatNVIDIA generation."""

    def __init__(
        self,
        settings: Settings,
        embeddings: Optional[Any] = None,
        qdrant_client: Optional[QdrantClient] = None,
        llm_factory: Optional[Callable[[], Any]] = None,
        embedding_dimension: int = _EMBEDDING_DIMENSION,
    ) -> None:
        self._settings = settings
        self._embeddings = embeddings
        self._qdrant_client = qdrant_client
        self._vectorstore: Optional[QdrantVectorStore] = None
        self._llm_factory = llm_factory
        self._llm: Optional[Any] = None
        self._embedding_dimension = embedding_dimension
        self._indexed_document_ids: Set[str] = set()
        self._text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )
        self._prompt = ChatPromptTemplate.from_messages([
            ("system", _SYSTEM_PROMPT),
            ("human", "{question}"),
        ])

    def _get_embeddings(self) -> Any:
        if self._embeddings is None:
            try:
                self._embeddings = FastEmbedEmbeddings()
            except Exception as exc:
                logger.exception("Failed to initialize FastEmbedEmbeddings: %s", type(exc).__name__)
                raise ExternalAIServiceError(
                    "Failed to initialize document embedding model.",
                    status_code=503,
                    error_code="EMBEDDING_INIT_FAILED",
                ) from exc
        return self._embeddings

    def _get_qdrant_client(self) -> QdrantClient:
        if self._qdrant_client is None:
            if self._settings.qdrant_path.strip():
                self._qdrant_client = QdrantClient(path=self._settings.qdrant_path.strip())
            else:
                self._qdrant_client = QdrantClient(location=":memory:")
        return self._qdrant_client

    def _ensure_collection(self) -> QdrantVectorStore:
        if self._vectorstore is not None:
            return self._vectorstore

        client = self._get_qdrant_client()
        collection_name = self._settings.qdrant_collection_name
        try:
            existing = [col.name for col in client.get_collections().collections]
            if collection_name not in existing:
                client.create_collection(
                    collection_name=collection_name,
                    vectors_config=VectorParams(size=self._embedding_dimension, distance=Distance.COSINE),
                )
            self._vectorstore = QdrantVectorStore(
                client=client,
                collection_name=collection_name,
                embedding=self._get_embeddings(),
            )
            return self._vectorstore
        except ExternalAIServiceError:
            raise
        except Exception as exc:
            logger.exception("Qdrant initialization failed: %s", type(exc).__name__)
            raise ExternalAIServiceError(
                "Vector database (Qdrant) initialization failed.",
                status_code=503,
                error_code="QDRANT_ERROR",
            ) from exc

    def _get_llm(self) -> Any:
        if self._llm is not None:
            return self._llm
        if self._llm_factory is not None:
            self._llm = self._llm_factory()
            return self._llm

        if not self._settings.has_nvidia_api_key:
            raise ExternalAIServiceError(
                "NVIDIA_API_KEY is not configured on the backend. Add your key to backend/.env to generate answers.",
                status_code=503,
                error_code="NVIDIA_KEY_MISSING",
            )

        self._llm = ChatNVIDIA(
            model=self._settings.nvidia_model,
            nvidia_api_key=self._settings.nvidia_api_key,
            temperature=self._settings.nvidia_temperature,
            max_completion_tokens=self._settings.nvidia_max_completion_tokens,
        )
        return self._llm

    def is_document_indexed(self, document_id: str) -> bool:
        if document_id in self._indexed_document_ids:
            return True
        if self._qdrant_client is None:
            return False
        try:
            res = self._qdrant_client.count(
                collection_name=self._settings.qdrant_collection_name,
                count_filter=Filter(
                    must=[FieldCondition(key="metadata.document_id", match=MatchValue(value=document_id))]
                ),
                exact=False,
            )
            if res.count > 0:
                self._indexed_document_ids.add(document_id)
                return True
        except Exception:
            return False
        return False

    def index_document(
        self,
        document_id: str,
        document_filename: str,
        extracted_pdf: ExtractedPdfContent,
    ) -> int:
        """Split extracted PDF pages into chunks and index into Qdrant with document_id metadata."""
        if self.is_document_indexed(document_id):
            logger.info("Document %s already indexed in Qdrant; skipping re-indexing.", document_id)
            return 0

        vectorstore = self._ensure_collection()
        chunks = self._text_splitter.split_documents(extracted_pdf.langchain_docs)
        if not chunks:
            raise ExternalAIServiceError(
                "No text chunks could be created from this PDF.",
                status_code=400,
                error_code="NO_CHUNKS_CREATED",
            )

        enriched_chunks: List[Document] = []
        for idx, chunk in enumerate(chunks):
            meta = dict(chunk.metadata)
            raw_page = meta.get("page")
            page_number = meta.get("page_number") or ((raw_page + 1) if isinstance(raw_page, int) else None)
            meta["document_id"] = document_id
            meta["document_filename"] = document_filename
            meta["content_hash"] = extracted_pdf.content_hash
            meta["chunk_index"] = idx
            if page_number is not None:
                meta["page_number"] = page_number
            enriched_chunks.append(Document(page_content=chunk.page_content, metadata=meta))

        try:
            vectorstore.add_documents(enriched_chunks)
        except Exception as exc:
            logger.exception("Failed to index chunks in Qdrant for document %s: %s", document_id, type(exc).__name__)
            raise ExternalAIServiceError(
                "Failed to index document embeddings into Qdrant.",
                status_code=503,
                error_code="QDRANT_INDEX_FAILED",
            ) from exc

        self._indexed_document_ids.add(document_id)
        return len(enriched_chunks)

    def delete_document_vectors(self, document_id: str) -> bool:
        """Delete all vectors belonging to document_id from Qdrant."""
        self._indexed_document_ids.discard(document_id)
        if self._qdrant_client is None:
            return True
        try:
            existing = [col.name for col in self._qdrant_client.get_collections().collections]
            if self._settings.qdrant_collection_name not in existing:
                return True
            self._qdrant_client.delete(
                collection_name=self._settings.qdrant_collection_name,
                points_selector=FilterSelector(
                    filter=Filter(
                        must=[FieldCondition(key="metadata.document_id", match=MatchValue(value=document_id))]
                    )
                ),
            )
            return True
        except Exception as exc:
            logger.warning("Failed deleting Qdrant vectors for %s: %s", document_id, type(exc).__name__)
            return False

    def retrieve_relevant_chunks(
        self,
        document_id: str,
        query: str,
        k: Optional[int] = None,
    ) -> List[Tuple[Document, Optional[float]]]:
        """Retrieve relevant chunks strictly filtered to document_id."""
        vectorstore = self._ensure_collection()
        doc_filter = Filter(
            must=[FieldCondition(key="metadata.document_id", match=MatchValue(value=document_id))]
        )
        top_k = k or self._settings.retrieval_k
        try:
            results = vectorstore.similarity_search_with_score(
                query=query,
                k=top_k,
                filter=doc_filter,
            )
            return [(doc, float(score)) for doc, score in results]
        except Exception as exc:
            logger.exception("Qdrant retrieval failed for %s: %s", document_id, type(exc).__name__)
            raise ExternalAIServiceError(
                "Failed to retrieve relevant passages from vector database.",
                status_code=503,
                error_code="QDRANT_RETRIEVAL_FAILED",
            ) from exc

    def _invoke_llm(self, context: str, question: str) -> str:
        llm = self._get_llm()
        chain = self._prompt | llm | StrOutputParser()
        try:
            answer = chain.invoke({"context": context, "question": question})
            return (answer or "").strip()
        except ExternalAIServiceError:
            raise
        except Exception as exc:
            msg = str(exc).lower()
            if "429" in msg or "rate limit" in msg:
                raise ExternalAIServiceError(
                    "NVIDIA API rate limit exceeded. Please wait briefly and try again.",
                    status_code=429,
                    error_code="NVIDIA_RATE_LIMIT",
                ) from exc
            if "401" in msg or "403" in msg or "unauthorized" in msg or "invalid api key" in msg:
                raise ExternalAIServiceError(
                    "NVIDIA API authentication failed. Please check NVIDIA_API_KEY in backend/.env.",
                    status_code=502,
                    error_code="NVIDIA_AUTH_ERROR",
                ) from exc
            if "timeout" in msg or "timed out" in msg:
                raise ExternalAIServiceError(
                    "The NVIDIA model request timed out. Please try again.",
                    status_code=504,
                    error_code="NVIDIA_TIMEOUT",
                ) from exc
            logger.warning("NVIDIA LLM invocation failed: %s", type(exc).__name__)
            raise ExternalAIServiceError(
                "Unable to generate answer from NVIDIA language model. Please verify connectivity and API configuration.",
                status_code=502,
                error_code="NVIDIA_API_ERROR",
            ) from exc

    def answer_question(
        self,
        document_id: str,
        document_filename: str,
        question: str,
        extra_context: Optional[str] = None,
        extra_page_number: Optional[int] = None,
    ) -> Tuple[str, List[SourceReference]]:
        """Retrieve relevant document context and generate a grounded answer via ChatNVIDIA."""
        retrieved = self.retrieve_relevant_chunks(document_id=document_id, query=question)

        if not retrieved and not extra_context:
            return (
                "No relevant passages were found in the selected document to answer this question.",
                [],
            )

        context_sections: List[str] = []
        sources: List[SourceReference] = []

        if extra_context:
            page_label = f"Page {extra_page_number}" if extra_page_number else "Matched Question Section"
            context_sections.append(f"[{page_label} - Extracted Question Context]\n{extra_context}")

        for doc, score in retrieved:
            meta = doc.metadata or {}
            page_num = meta.get("page_number")
            if page_num is None and isinstance(meta.get("page"), int):
                page_num = meta["page"] + 1
            chunk_idx = meta.get("chunk_index")
            page_prefix = f"Page {page_num}" if page_num is not None else "Unknown page"
            context_sections.append(f"[{page_prefix}]\n{doc.page_content}")
            excerpt = doc.page_content.strip().replace("\n", " ")
            if len(excerpt) > 360:
                excerpt = excerpt[:357] + "..."
            sources.append(
                SourceReference(
                    document_id=document_id,
                    document_filename=document_filename,
                    page_number=page_num,
                    chunk_index=chunk_idx,
                    excerpt=excerpt,
                    score=round(score, 4) if score is not None else None,
                )
            )

        full_context = "\n\n---\n\n".join(context_sections)
        answer = self._invoke_llm(context=full_context, question=question)
        if not answer:
            raise ExternalAIServiceError(
                "The NVIDIA language model returned an empty response.",
                status_code=502,
                error_code="EMPTY_LLM_RESPONSE",
            )
        return answer, sources

    def check_ready(self) -> Tuple[bool, bool]:
        """Return (qdrant_ready, embeddings_ready) without triggering network downloads."""
        qdrant_ready = True
        try:
            self._get_qdrant_client().get_collections()
        except Exception:
            qdrant_ready = False
        embeddings_ready = self._embeddings is not None
        return qdrant_ready, embeddings_ready
