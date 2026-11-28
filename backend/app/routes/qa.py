"""Question-answering routes for free-text and question-number modes."""

from fastapi import APIRouter, Depends

from app.dependencies import AppServices, get_services
from app.schemas.qa import (
    AskByNumberRequest,
    AskQuestionRequest,
    AskResponse,
    QuestionCandidate,
)
from app.utils.errors import QuestionNotFoundError, ValidationAppError

router = APIRouter(prefix="/api", tags=["Q&A"])


@router.post("/ask", response_model=AskResponse)
def ask_question(
    payload: AskQuestionRequest,
    services: AppServices = Depends(get_services),
) -> AskResponse:
    """Answer a free-text question grounded in the selected document and persist to MongoDB."""
    doc, _ = services.document_service.load_extracted_and_ensure_indexed(payload.document_id)
    answer, sources = services.rag_service.answer_question(
        document_id=doc.document_id,
        document_filename=doc.original_filename,
        question=payload.question,
    )

    history_item = services.history_service.save_interaction(
        document_id=doc.document_id,
        document_filename=doc.original_filename,
        question_mode="free_text",
        user_question=payload.question,
        generated_answer=answer,
        sources=sources,
        model_name=services.settings.nvidia_model,
    )

    return AskResponse(
        status="answered",
        interaction_id=history_item.interaction_id,
        document_id=doc.document_id,
        document_filename=doc.original_filename,
        question_mode="free_text",
        user_question=payload.question,
        answer=answer,
        sources=sources,
        model_name=services.settings.nvidia_model,
        history_saved=True,
    )


@router.post("/ask-by-number", response_model=AskResponse)
def ask_by_question_number(
    payload: AskByNumberRequest,
    services: AppServices = Depends(get_services),
) -> AskResponse:
    """Extract a numbered question from the PDF, answer it with RAG, and persist to MongoDB."""
    doc, extracted_pdf = services.document_service.load_extracted_and_ensure_indexed(payload.document_id)
    lookup = services.question_service.find_question(
        pages=extracted_pdf.pages,
        question_number=payload.question_number,
    )

    if lookup.status == "not_found":
        raise QuestionNotFoundError(payload.question_number)

    if lookup.status == "ambiguous":
        if payload.confirmed_candidate_index is None:
            candidates = [
                QuestionCandidate(
                    candidate_index=idx,
                    question_number=item.question_number,
                    marker=item.marker,
                    question_text=item.question_text,
                    page_number=item.page_number,
                )
                for idx, item in enumerate(lookup.candidates)
            ]
            return AskResponse(
                status="ambiguous",
                document_id=doc.document_id,
                document_filename=doc.original_filename,
                question_mode="question_number",
                requested_question_number=payload.question_number,
                user_question=f"Question {payload.question_number}",
                candidates=candidates,
                message=(
                    f"Multiple matches were found for question number {payload.question_number}. "
                    "Please confirm which question you want answered."
                ),
            )
        if payload.confirmed_candidate_index >= len(lookup.candidates):
            raise ValidationAppError(
                "Selected candidate index is out of range.",
                error_code="INVALID_CANDIDATE_INDEX",
                status_code=400,
            )
        selected_question = lookup.candidates[payload.confirmed_candidate_index]
    else:
        assert lookup.selected is not None
        selected_question = lookup.selected

    prompt_question = (
        f"Question {payload.question_number} (extracted from document): "
        f"{selected_question.question_text}"
    )
    answer, sources = services.rag_service.answer_question(
        document_id=doc.document_id,
        document_filename=doc.original_filename,
        question=prompt_question,
        extra_context=selected_question.surrounding_context,
        extra_page_number=selected_question.page_number,
    )

    history_item = services.history_service.save_interaction(
        document_id=doc.document_id,
        document_filename=doc.original_filename,
        question_mode="question_number",
        requested_question_number=payload.question_number,
        detected_question_text=selected_question.question_text,
        user_question=f"Question {payload.question_number}",
        generated_answer=answer,
        sources=sources,
        model_name=services.settings.nvidia_model,
    )

    return AskResponse(
        status="answered",
        interaction_id=history_item.interaction_id,
        document_id=doc.document_id,
        document_filename=doc.original_filename,
        question_mode="question_number",
        requested_question_number=payload.question_number,
        detected_question_text=selected_question.question_text,
        user_question=f"Question {payload.question_number}",
        answer=answer,
        sources=sources,
        model_name=services.settings.nvidia_model,
        history_saved=True,
    )
