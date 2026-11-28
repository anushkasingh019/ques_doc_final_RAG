"""Structured logging configuration that avoids leaking sensitive values."""

import logging
import re
from typing import Iterable


_SECRET_PATTERNS: Iterable[re.Pattern[str]] = (
    re.compile(r"(mongodb(?:\+srv)?://[^:]+:)([^@]+)(@)", re.IGNORECASE),
    re.compile(r"(nvapi-[A-Za-z0-9_-]{8,})", re.IGNORECASE),
)


class SecretMaskingFilter(logging.Filter):
    """Mask accidental secret patterns in log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            msg = record.msg
            for pattern in _SECRET_PATTERNS:
                if pattern.groups == 3:
                    msg = pattern.sub(r"\1***\3", msg)
                else:
                    msg = pattern.sub("***", msg)
            record.msg = msg
        return True


def configure_logging(level: str = "INFO") -> None:
    """Configure root application logging."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    mask_filter = SecretMaskingFilter()
    for handler in logging.getLogger().handlers:
        handler.addFilter(mask_filter)
