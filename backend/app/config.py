"""Centralized configuration for DocuMind AI backend."""

from functools import lru_cache
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent

# Load .env from backend/.env first, then project root .env if present
load_dotenv(BACKEND_DIR / ".env", override=False)
load_dotenv(PROJECT_ROOT / ".env", override=False)


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "DocuMind AI"
    app_subtitle: str = "Your Intelligent PDF Question Answering Assistant"
    app_version: str = "1.0.0"

    # NVIDIA LLM Configuration
    nvidia_api_key: str = ""
    nvidia_model: str = "nvidia/nemotron-3.5-lightning-30b-a3b"
    nvidia_temperature: float = 0.2
    nvidia_max_completion_tokens: int = 2500
    nvidia_timeout_seconds: float = 60.0

    # MongoDB Atlas Configuration
    mongodb_uri: str = ""
    mongodb_db_name: str = "documind_ai"
    mongodb_timeout_ms: int = 5000

    # Qdrant Configuration
    qdrant_collection_name: str = "rag_collection"
    qdrant_path: str = ""

    # RAG Configuration (preserved from main.py)
    chunk_size: int = 600
    chunk_overlap: int = 80
    retrieval_k: int = 3

    # Storage & Validation
    upload_dir: str = "data/uploads"
    max_upload_size_mb: int = 25

    # CORS
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Logging
    log_level: str = "INFO"

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def resolved_upload_dir(self) -> Path:
        path = Path(self.upload_dir)
        if not path.is_absolute():
            path = BACKEND_DIR / path
        return path.resolve()

    @property
    def allowed_origins_list(self) -> List[str]:
        return [
            origin.strip()
            for origin in self.allowed_origins.split(",")
            if origin.strip()
        ]

    @property
    def has_nvidia_api_key(self) -> bool:
        key = self.nvidia_api_key.strip()
        return bool(key) and key != "your_nvidia_api_key_here"

    @property
    def has_mongodb_uri(self) -> bool:
        uri = self.mongodb_uri.strip()
        return bool(uri) and "<username>" not in uri and "<password>" not in uri


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
