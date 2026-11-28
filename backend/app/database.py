"""Managed MongoDB Atlas connection and index setup."""

import logging
from typing import Optional, Tuple

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import InvalidURI, OperationFailure, PyMongoError

from app.config import Settings, get_settings
from app.utils.errors import DatabaseUnavailableError

logger = logging.getLogger(__name__)


class MongoDatabaseManager:
    """Single managed MongoDB connection lifecycle."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: Optional[MongoClient] = None
        self._indexes_ensured = False

    def _create_client(self) -> MongoClient:
        if not self._settings.has_mongodb_uri:
            raise DatabaseUnavailableError(
                "MONGODB_URI is not configured. Set a valid MongoDB Atlas connection string in backend/.env."
            )
        try:
            return MongoClient(
                self._settings.mongodb_uri,
                serverSelectionTimeoutMS=self._settings.mongodb_timeout_ms,
                connectTimeoutMS=self._settings.mongodb_timeout_ms,
                socketTimeoutMS=15000,
                tz_aware=True,
            )
        except (InvalidURI, ValueError) as exc:
            raise DatabaseUnavailableError(
                "Invalid MONGODB_URI format. Ensure special characters in your username/password (such as @, :, /, #) are URL-encoded."
            ) from exc

    def get_database(self) -> Database:
        if self._client is None:
            self._client = self._create_client()
        db = self._client[self._settings.mongodb_db_name]
        if not self._indexes_ensured:
            self._ensure_indexes(db)
        return db

    def _ensure_indexes(self, db: Database) -> None:
        try:
            docs_col = db["documents"]
            docs_col.create_index([("document_id", ASCENDING)], unique=True)
            docs_col.create_index([("content_hash", ASCENDING)])
            docs_col.create_index([("upload_timestamp", DESCENDING)])
            docs_col.create_index([("owner_id", ASCENDING)])

            history_col = db["question_history"]
            history_col.create_index([("interaction_id", ASCENDING)], unique=True)
            history_col.create_index([("document_id", ASCENDING), ("created_at", DESCENDING)])
            history_col.create_index([("created_at", DESCENDING)])
            history_col.create_index([("owner_id", ASCENDING)])

            self._indexes_ensured = True
        except InvalidURI as exc:
            raise DatabaseUnavailableError(
                "Invalid MONGODB_URI format. Remove any < > brackets and URL-encode special characters (e.g. @ -> %40) in your password."
            ) from exc
        except OperationFailure as exc:
            logger.warning("MongoDB authentication/operation failed: code=%s", exc.code)
            if exc.code == 8000 or "auth" in str(exc).lower():
                raise DatabaseUnavailableError(
                    "MongoDB Atlas authentication failed (bad auth). Verify your Database Access username and password in backend/.env."
                ) from exc
            raise DatabaseUnavailableError(
                "MongoDB Atlas rejected the operation. Check database user permissions."
            ) from exc
        except PyMongoError as exc:
            logger.warning("Failed to ensure MongoDB indexes: %s", type(exc).__name__)
            raise DatabaseUnavailableError(
                "Unable to connect to MongoDB Atlas. Please verify MONGODB_URI and network access."
            ) from exc

    @property
    def documents_collection(self) -> Collection:
        return self.get_database()["documents"]

    @property
    def history_collection(self) -> Collection:
        return self.get_database()["question_history"]

    def check_health(self) -> Tuple[bool, Optional[str]]:
        """Ping MongoDB and return (connected, error_message)."""
        if not self._settings.has_mongodb_uri:
            return False, "MONGODB_URI is not configured."
        try:
            if self._client is None:
                self._client = self._create_client()
            self._client.admin.command("ping")
            if not self._indexes_ensured:
                self._ensure_indexes(self._client[self._settings.mongodb_db_name])
            return True, None
        except DatabaseUnavailableError as exc:
            return False, exc.message
        except InvalidURI:
            return (
                False,
                "Invalid MONGODB_URI format. Remove any < > brackets and URL-encode special characters (e.g. @ -> %40) in your password.",
            )
        except OperationFailure as exc:
            logger.warning("MongoDB authentication/operation failed: code=%s", exc.code)
            if exc.code == 8000 or "auth" in str(exc).lower():
                return (
                    False,
                    "MongoDB Atlas authentication failed (bad auth). Verify your Database Access username and password in backend/.env.",
                )
            return False, "MongoDB Atlas rejected the operation. Check database user permissions."
        except PyMongoError as exc:
            logger.warning("MongoDB health check failed: %s", type(exc).__name__)
            return False, "Cannot reach MongoDB Atlas cluster."

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
            self._indexes_ensured = False


_db_manager: Optional[MongoDatabaseManager] = None


def get_db_manager() -> MongoDatabaseManager:
    global _db_manager
    if _db_manager is None:
        _db_manager = MongoDatabaseManager(get_settings())
    return _db_manager
