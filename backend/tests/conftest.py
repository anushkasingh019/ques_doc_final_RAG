"""Shared test fixtures, synthetic PDF builder, and fake MongoDB/LLM doubles."""

from pathlib import Path
import sys
from typing import Any, Dict, List, Optional

from langchain_core.embeddings import Embeddings
from langchain_core.language_models.fake_chat_models import FakeListChatModel
import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings  # noqa: E402
from app.dependencies import AppServices, build_services  # noqa: E402
from app.services.rag_service import RagService  # noqa: E402
from app.utils.storage import LocalDocumentStorage  # noqa: E402


def build_minimal_pdf(pages_text: List[str]) -> bytes:
    """Create a valid minimal multi-page PDF byte payload readable by PyPDFLoader."""
    objects: List[bytes] = []

    # 1: Catalog, 2: Pages
    page_obj_nums = [3 + i * 2 for i in range(len(pages_text))]
    kids_str = " ".join(f"{n} 0 R" for n in page_obj_nums)
    font_obj_num = 3 + len(pages_text) * 2

    objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    objects.append(f"2 0 obj\n<< /Type /Pages /Kids [{kids_str}] /Count {len(pages_text)} >>\nendobj\n".encode("ascii"))

    for i, text in enumerate(pages_text):
        page_num = 3 + i * 2
        content_num = page_num + 1
        lines = text.splitlines() or [""]
        commands = ["BT", "/F1 12 Tf", "50 750 Td"]
        for line_idx, line in enumerate(lines):
            escaped = (
                line.replace("\\", "\\\\")
                .replace("(", "\\(")
                .replace(")", "\\)")
            )
            if line_idx > 0:
                commands.append("0 -16 Td")
            commands.append(f"({escaped}) Tj")
        commands.append("ET")
        stream_bytes = "\n".join(commands).encode("latin-1", errors="replace")

        objects.append(
            f"{page_num} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {font_obj_num} 0 R >> >> /Contents {content_num} 0 R >>\nendobj\n".encode("ascii")
        )
        objects.append(
            f"{content_num} 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        )

    objects.append(
        f"{font_obj_num} 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n".encode("ascii")
    )

    header = b"%PDF-1.4\n"
    offsets = [0]
    body = bytearray(header)
    for obj in objects:
        offsets.append(len(body))
        body.extend(obj)

    xref_pos = len(body)
    body.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    body.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        body.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    body.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(body)


class DeterministicFakeEmbeddings(Embeddings):
    """Lightweight deterministic 384-dim embeddings for fast offline Qdrant tests."""

    def _encode(self, text: str) -> List[float]:
        vec = [0.0] * 384
        tokens = text.lower().split()
        if not tokens:
            vec[0] = 1.0
            return vec
        for tok in tokens:
            idx = sum(ord(c) for c in tok) % 384
            vec[idx] += 1.0
        norm = sum(v * v for v in vec) ** 0.5 or 1.0
        return [v / norm for v in vec]

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self._encode(t) for t in texts]

    def embed_query(self, text: str) -> List[float]:
        return self._encode(text)


class InMemoryMongoCursor:
    def __init__(self, docs: List[Dict[str, Any]]) -> None:
        self._docs = docs

    def sort(self, field: str, direction: int) -> "InMemoryMongoCursor":
        reverse = direction < 0
        self._docs = sorted(self._docs, key=lambda d: d.get(field) or "", reverse=reverse)
        return self

    def limit(self, count: int) -> "InMemoryMongoCursor":
        self._docs = self._docs[:count]
        return self

    def __iter__(self):
        return iter(self._docs)


class _InsertResult:
    def __init__(self, inserted_id: Any) -> None:
        self.inserted_id = inserted_id


class _DeleteResult:
    def __init__(self, deleted_count: int) -> None:
        self.deleted_count = deleted_count


class InMemoryMongoCollection:
    def __init__(self) -> None:
        self.items: List[Dict[str, Any]] = []

    def find_one(self, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        for doc in self.items:
            if all(doc.get(k) == v for k, v in query.items()):
                return dict(doc)
        return None

    def find(self, query: Optional[Dict[str, Any]] = None) -> InMemoryMongoCursor:
        query = query or {}
        matched = [
            dict(doc)
            for doc in self.items
            if all(doc.get(k) == v for k, v in query.items())
        ]
        return InMemoryMongoCursor(matched)

    def insert_one(self, doc: Dict[str, Any]) -> _InsertResult:
        stored = dict(doc)
        self.items.append(stored)
        return _InsertResult(stored.get("document_id") or stored.get("interaction_id"))

    def update_one(self, query: Dict[str, Any], update: Dict[str, Any]) -> None:
        for doc in self.items:
            if all(doc.get(k) == v for k, v in query.items()):
                if "$set" in update:
                    doc.update(update["$set"])
                return

    def delete_one(self, query: Dict[str, Any]) -> _DeleteResult:
        for idx, doc in enumerate(self.items):
            if all(doc.get(k) == v for k, v in query.items()):
                self.items.pop(idx)
                return _DeleteResult(1)
        return _DeleteResult(0)

    def delete_many(self, query: Dict[str, Any]) -> _DeleteResult:
        before = len(self.items)
        self.items = [
            doc for doc in self.items if not all(doc.get(k) == v for k, v in query.items())
        ]
        return _DeleteResult(before - len(self.items))


class FakeMongoDatabaseManager:
    """In-memory double implementing the MongoDatabaseManager interface."""

    def __init__(self, healthy: bool = True) -> None:
        self.healthy = healthy
        self.documents_collection = InMemoryMongoCollection()
        self.history_collection = InMemoryMongoCollection()

    def check_health(self) -> tuple[bool, Optional[str]]:
        if self.healthy:
            return True, None
        return False, "Simulated MongoDB outage"

    def close(self) -> None:
        pass


@pytest.fixture()
def test_services(tmp_path: Path) -> AppServices:
    settings = Settings(
        nvidia_api_key="nvapi-test-placeholder-key-for-unit-tests",
        mongodb_uri="mongodb+srv://test:test@example.mongodb.net/?retryWrites=true",
        upload_dir=str(tmp_path / "uploads"),
        qdrant_path="",
        chunk_size=600,
        chunk_overlap=80,
        retrieval_k=3,
    )
    fake_db = FakeMongoDatabaseManager(healthy=True)
    storage = LocalDocumentStorage(tmp_path / "uploads")
    rag_service = RagService(
        settings=settings,
        embeddings=DeterministicFakeEmbeddings(),
        llm_factory=lambda: FakeListChatModel(
            responses=[
                "Based on the document, regression analysis models the relationship between dependent and independent variables."
            ]
        ),
    )
    return build_services(
        settings=settings,
        db_manager=fake_db,  # type: ignore[arg-type]
        storage=storage,
        rag_service=rag_service,
    )
