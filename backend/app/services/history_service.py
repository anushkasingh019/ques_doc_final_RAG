"""MongoDB persistence service for Q&A interaction history."""

from datetime import datetime, timezone
import logging
from typing import List, Literal, Optional
import uuid

from pymongo.errors import PyMongoError

from app.database import MongoDatabaseManager
from app.schemas.history import HistoryItem
from app.schemas.qa import SourceReference
from app.utils.errors import DatabaseUnavailableError, HistoryNotFoundError

logger = logging.getLogger(__name__)


class HistoryService:
    """Stores and retrieves Q&A interactions in MongoDB."""

    def __init__(self, db_manager: MongoDatabaseManager) -> None:
        self._db = db_manager

    @staticmethod
    def _from_mongo(raw: dict) -> HistoryItem:
        cleaned = {k: v for k, v in raw.items() if k != "_id"}
        return HistoryItem(**cleaned)

    def save_interaction(
        self,
        document_id: str,
        document_filename: str,
        question_mode: Literal["free_text", "question_number"],
        user_question: str,
        generated_answer: str,
        sources: List[SourceReference],
        requested_question_number: Optional[int] = None,
        detected_question_text: Optional[str] = None,
        model_name: Optional[str] = None,
        owner_id: Optional[str] = None,
    ) -> HistoryItem:
        """Validate and persist a Q&A interaction in MongoDB with UTC timestamp."""
        item = HistoryItem(
            interaction_id=str(uuid.uuid4()),
            document_id=document_id,
            document_filename=document_filename,
            question_mode=question_mode,
            requested_question_number=requested_question_number,
            detected_question_text=detected_question_text,
            user_question=user_question,
            generated_answer=generated_answer,
            sources=sources,
            created_at=datetime.now(timezone.utc),
            model_name=model_name,
            owner_id=owner_id,
        )
        try:
            self._db.history_collection.insert_one(item.model_dump())
            return item
        except PyMongoError as exc:
            logger.warning("Failed to persist Q&A history in MongoDB: %s", type(exc).__name__)
            raise DatabaseUnavailableError(
                "Answer was generated, but saving interaction history to MongoDB failed."
            ) from exc

    def list_history(
        self,
        document_id: Optional[str] = None,
        limit: int = 50,
    ) -> List[HistoryItem]:
        query = {"document_id": document_id} if document_id else {}
        try:
            cursor = (
                self._db.history_collection.find(query)
                .sort("created_at", -1)
                .limit(max(1, min(limit, 200)))
            )
            return [self._from_mongo(raw) for raw in cursor]
        except PyMongoError as exc:
            logger.warning("Failed to list history from MongoDB: %s", type(exc).__name__)
            raise DatabaseUnavailableError("Failed to retrieve history from MongoDB.") from exc

    def get_interaction(self, interaction_id: str) -> HistoryItem:
        try:
            raw = self._db.history_collection.find_one({"interaction_id": interaction_id})
        except PyMongoError as exc:
            logger.warning("Failed to fetch history item %s: %s", interaction_id, type(exc).__name__)
            raise DatabaseUnavailableError("Failed to retrieve history item from MongoDB.") from exc

        if not raw:
            raise HistoryNotFoundError(interaction_id)
        return self._from_mongo(raw)

    def delete_interaction(self, interaction_id: str) -> bool:
        try:
            res = self._db.history_collection.delete_one({"interaction_id": interaction_id})
        except PyMongoError as exc:
            logger.warning("Failed to delete history item %s: %s", interaction_id, type(exc).__name__)
            raise DatabaseUnavailableError("Failed to delete history item from MongoDB.") from exc
        if res.deleted_count == 0:
            raise HistoryNotFoundError(interaction_id)
        return True

    def clear_history(self, document_id: Optional[str] = None) -> int:
        query = {"document_id": document_id} if document_id else {}
        try:
            res = self._db.history_collection.delete_many(query)
            return int(res.deleted_count)
        except PyMongoError as exc:
            logger.warning("Failed to clear history in MongoDB: %s", type(exc).__name__)
            raise DatabaseUnavailableError("Failed to clear history in MongoDB.") from exc
