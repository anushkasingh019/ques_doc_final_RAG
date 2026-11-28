"""FastAPI endpoint tests covering uploads, Q&A, missing questions, history, and error handling."""

from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import build_minimal_pdf


def test_health_endpoint(test_services) -> None:
    app = create_app(services_override=test_services)
    with TestClient(app) as client:
        res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["app_name"] == "DocuMind AI"
    assert body["dependencies"]["mongodb_connected"] is True
    assert body["dependencies"]["qdrant_ready"] is True


def test_invalid_pdf_upload_rejected(test_services) -> None:
    app = create_app(services_override=test_services)
    with TestClient(app) as client:
        # Non-PDF file extension
        res_txt = client.post(
            "/api/documents/upload",
            files={"file": ("notes.txt", b"hello world", "text/plain")},
        )
        assert res_txt.status_code == 400
        assert res_txt.json()["error_code"] == "INVALID_FILE_TYPE"

        # PDF extension with invalid magic bytes
        res_fake = client.post(
            "/api/documents/upload",
            files={"file": ("fake.pdf", b"not actually a pdf", "application/pdf")},
        )
        assert res_fake.status_code == 400
        assert res_fake.json()["error_code"] == "INVALID_PDF_HEADER"


def test_valid_pdf_upload_ask_by_number_and_history(test_services) -> None:
    pdf_bytes = build_minimal_pdf([
        "Statistics Lecture Notes\n"
        "Q1. Define probability.\n"
        "Probability quantifies uncertainty between 0 and 1.\n"
        "Q5. What is regression analysis?\n"
        "Regression analysis estimates relationships among variables."
    ])
    app = create_app(services_override=test_services)

    with TestClient(app) as client:
        # 1. Upload valid PDF
        upload_res = client.post(
            "/api/documents/upload",
            files={"file": ("STATS.pdf", pdf_bytes, "application/pdf")},
        )
        assert upload_res.status_code == 201
        doc_data = upload_res.json()["document"]
        doc_id = doc_data["document_id"]
        assert doc_data["processing_status"] == "ready"
        assert doc_data["page_count"] == 1
        assert doc_data["chunk_count"] >= 1

        # 2. Ask by question number 5
        ask_num_res = client.post(
            "/api/ask-by-number",
            json={"document_id": doc_id, "question_number": 5},
        )
        assert ask_num_res.status_code == 200
        qa_body = ask_num_res.json()
        assert qa_body["status"] == "answered"
        assert qa_body["requested_question_number"] == 5
        assert "What is regression analysis?" in qa_body["detected_question_text"]
        assert qa_body["history_saved"] is True
        assert len(qa_body["sources"]) >= 1
        assert qa_body["sources"][0]["page_number"] == 1

        # 3. Missing question number returns clear 404 message
        missing_res = client.post(
            "/api/ask-by-number",
            json={"document_id": doc_id, "question_number": 99},
        )
        assert missing_res.status_code == 404
        assert missing_res.json()["error"] == "Question number 99 was not found in the selected document."

        # 4. Free-text validation rejects blank question
        blank_res = client.post(
            "/api/ask",
            json={"document_id": doc_id, "question": "   "},
        )
        assert blank_res.status_code == 422

        # 5. Free-text question succeeds & persists
        free_res = client.post(
            "/api/ask",
            json={"document_id": doc_id, "question": "Explain probability."},
        )
        assert free_res.status_code == 200
        interaction_id = free_res.json()["interaction_id"]

        # 6. History endpoints return saved interactions
        hist_res = client.get("/api/history")
        assert hist_res.status_code == 200
        assert hist_res.json()["total"] == 2

        item_res = client.get(f"/api/history/{interaction_id}")
        assert item_res.status_code == 200
        assert item_res.json()["user_question"] == "Explain probability."

        # 7. Delete document removes metadata, file, and vectors
        del_res = client.delete(f"/api/documents/{doc_id}")
        assert del_res.status_code == 200
        assert del_res.json()["deleted_from_db"] is True
        assert del_res.json()["deleted_from_storage"] is True
        assert del_res.json()["deleted_from_vectors"] is True


def test_mongodb_unavailable_returns_503(test_services) -> None:
    from pymongo.errors import PyMongoError

    test_services.db_manager.healthy = False
    app = create_app(services_override=test_services)
    with TestClient(app) as client:
        health_res = client.get("/api/health")
        assert health_res.status_code == 200
        assert health_res.json()["status"] == "degraded"
        assert health_res.json()["dependencies"]["mongodb_connected"] is False

        def raise_mongo(*_args, **_kwargs):
            raise PyMongoError("Simulated Atlas timeout")

        test_services.db_manager.documents_collection.find = raise_mongo  # type: ignore[method-assign]
        docs_res = client.get("/api/documents")
        assert docs_res.status_code == 503
        assert docs_res.json()["error_code"] == "DATABASE_UNAVAILABLE"
