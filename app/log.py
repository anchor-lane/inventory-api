"""JSON lines on stdout with level, msg, time (ISO 8601) and trace_id (service contract, "Logs")."""

import json
import logging
import re
import sys
from contextvars import ContextVar
from datetime import UTC, datetime

# Set per request by the middleware in app.main; added to every line logged while it runs.
trace_id: ContextVar[str | None] = ContextVar("trace_id", default=None)

_LEVELS = {"fatal": 50, "error": 40, "warn": 30, "info": 20, "debug": 10, "trace": 5}
_NAMES = {50: "fatal", 40: "error", 30: "warn", 20: "info", 10: "debug", 5: "trace"}
# Attributes every LogRecord has (and uvicorn's ANSI copy of the message); anything else came
# from `extra=` and is logged as a field.
_STANDARD = set(vars(logging.makeLogRecord({}))) | {"message", "asctime", "color_message"}
_TRACEPARENT = re.compile(r"^[\da-f]{2}-([\da-f]{32})-[\da-f]{16}-[\da-f]{2}$")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        line: dict[str, object] = {
            "level": _NAMES.get(record.levelno, record.levelname.lower()),
            "time": datetime.fromtimestamp(record.created, UTC)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "msg": record.getMessage(),
            "logger": record.name,
        }
        if (current := trace_id.get()) is not None:
            line["trace_id"] = current
        line.update({k: v for k, v in vars(record).items() if k not in _STANDARD})
        if record.exc_info:
            line["err"] = self.formatException(record.exc_info)
        return json.dumps(line, default=str, separators=(",", ":"))


def configure_logging(level: str) -> None:
    """Route every logger (uvicorn's included) through one JSON handler on stdout."""
    logging.addLevelName(5, "TRACE")
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(_LEVELS.get(level, logging.CRITICAL + 1))  # "silent" logs nothing
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logging.getLogger(name).handlers.clear()
        logging.getLogger(name).propagate = True


def trace_id_of(traceparent: str | None) -> str | None:
    """The trace ID from a W3C `traceparent` header (00-<trace id>-<span id>-<flags>)."""
    match = _TRACEPARENT.match(traceparent or "")
    return match.group(1) if match else None
