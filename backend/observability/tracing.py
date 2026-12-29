import logging
import re

import langsmith as ls
from langsmith.anonymizer import create_secret_anonymizer

from config import settings
from graph.streaming import SENSITIVE_KEYS
from security.pii_redaction import PAN_PATTERN, SECRET_CODE_PATTERN

logger = logging.getLogger(__name__)
REDACTED = "[REDACTED]"

_scrub = create_secret_anonymizer(
    extra_rules=[
        {"pattern": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "replace": "[EMAIL]"},
        {"pattern": re.compile(PAN_PATTERN), "replace": "[PAN]"},
        {"pattern": re.compile(SECRET_CODE_PATTERN), "replace": REDACTED},
        {"pattern": re.compile(r"(?<![\w.-])\+?\d{9,18}(?![\w-])"), "replace": "[NUMBER]"},
    ]
)

_KEYS = SENSITIVE_KEYS | {
    "api_key",
    "idempotency_key",
    "email",
    "phone",
    "password_hash",
}


def _mask_keys(value):
    if isinstance(value, dict):
        return {
            key: REDACTED if str(key).lower() in _KEYS else _mask_keys(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_mask_keys(item) for item in value]
    return value


def mask_trace(data: dict) -> dict:
    return _scrub(_mask_keys(data))


def setup_tracing() -> ls.Client | None:
    if not settings.LANGSMITH_TRACING:
        ls.configure(enabled=False)
        return None
    if not settings.LANGSMITH_API_KEY:
        logger.warning("LANGSMITH_TRACING is on but LANGSMITH_API_KEY is missing")
        ls.configure(enabled=False)
        return None

    hide = settings.LANGSMITH_HIDE_PAYLOADS
    client = ls.Client(
        api_key=settings.LANGSMITH_API_KEY,
        api_url=settings.LANGSMITH_ENDPOINT,
        anonymizer=mask_trace,
        hide_inputs=hide,
        hide_outputs=hide,
    )
    ls.configure(
        client=client,
        enabled=True,
        project_name=settings.LANGSMITH_PROJECT,
    )
    logger.info("LangSmith tracing enabled for project %s", settings.LANGSMITH_PROJECT)
    return client