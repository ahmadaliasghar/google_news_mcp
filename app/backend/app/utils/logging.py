import logging
import uuid
from typing import Any

import structlog

# Redact keys that might contain secrets
REDACT_KEYS = frozenset({"authorization", "cookie", "api_key", "apikey", "password", "secret", "token"})


def redact_dict(d: dict[str, Any]) -> dict[str, Any]:
    out = {}
    for k, v in d.items():
        key_lower = k.lower()
        if any(redact in key_lower for redact in REDACT_KEYS):
            out[k] = "[REDACTED]"
        elif isinstance(v, dict):
            out[k] = redact_dict(v)
        else:
            out[k] = v
    return out


def add_request_context(logger: logging.Logger, method: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    """Add request_id and user_id from context vars if set."""
    from structlog.contextvars import get_contextvars
    ctx = get_contextvars()
    if "request_id" in ctx:
        event_dict["request_id"] = ctx["request_id"]
    if "user_id" in ctx:
        event_dict["user_id"] = str(ctx["user_id"])
    return event_dict


def configure_logging() -> None:
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            add_request_context,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)
