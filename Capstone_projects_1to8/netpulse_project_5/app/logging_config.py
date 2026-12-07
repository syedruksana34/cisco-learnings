import logging
import re
import sys
import threading
import traceback
from typing import Any

import structlog
from structlog.stdlib import BoundLogger, LoggerFactory, ProcessorFormatter


SENSITIVE_FIELDS = {"password", "token", "api_key", "authorization", "secret"}
SAFE_DEVICE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_configuration_lock = threading.Lock()
_configured = False


class _CurrentStdout:
    def write(self, message: str) -> int:
        return sys.stdout.write(message)

    def flush(self) -> None:
        sys.stdout.flush()

    def __getattr__(self, name: str) -> Any:
        return getattr(sys.stdout, name)


def _redact_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: "***" if isinstance(key, str) and key.lower() in SENSITIVE_FIELDS else _redact_value(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_value(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_redact_value(item) for item in value)
    return value


def redact_sensitive_fields(
    logger: Any, method_name: str, event_dict: dict[str, Any]
) -> dict[str, Any]:
    return _redact_value(event_dict)


def remove_raw_exception(
    logger: Any, method_name: str, event_dict: dict[str, Any]
) -> dict[str, Any]:
    event_dict.pop("exc_info", None)
    event_dict.pop("exception", None)
    return event_dict


def safe_device_id(device_id: str) -> str:
    return device_id if SAFE_DEVICE_ID.fullmatch(device_id) else "[invalid]"


def safe_stack_trace(error: BaseException) -> list[str]:
    return [
        f"{frame.filename}:{frame.lineno} in {frame.name}"
        for frame in traceback.extract_tb(error.__traceback__)
    ]


def configure_logging() -> None:
    global _configured

    with _configuration_lock:
        if _configured:
            return

        timestamp = structlog.processors.TimeStamper(fmt="iso", utc=True)
        formatter = ProcessorFormatter(
            foreign_pre_chain=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.add_log_level,
                timestamp,
                redact_sensitive_fields,
            ],
            processors=[
                remove_raw_exception,
                ProcessorFormatter.remove_processors_meta,
                structlog.processors.JSONRenderer(),
            ],
        )
        app_logger = logging.getLogger("app")
        app_logger.setLevel(logging.INFO)
        app_logger.propagate = False
        if not any(getattr(handler, "_netpulse_json_handler", False) for handler in app_logger.handlers):
            handler = logging.StreamHandler(_CurrentStdout())
            handler.setLevel(logging.INFO)
            handler.setFormatter(formatter)
            handler._netpulse_json_handler = True
            app_logger.addHandler(handler)

        structlog.configure(
            processors=[
                structlog.contextvars.merge_contextvars,
                structlog.processors.add_log_level,
                timestamp,
                redact_sensitive_fields,
                ProcessorFormatter.wrap_for_formatter,
            ],
            logger_factory=LoggerFactory(),
            wrapper_class=BoundLogger,
            cache_logger_on_first_use=True,
        )
        _configured = True