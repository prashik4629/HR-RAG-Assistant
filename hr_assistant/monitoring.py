"""Local monitoring and operational metrics."""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock

from hr_assistant import config

logger = logging.getLogger(__name__)

_lock = RLock()

ALLOWED_EVENTS = {
    "request_started",
    "request_completed",
    "request_failed",
    "request_blocked",
    "cache_hit",
    "cache_miss",
    "cache_bypass",
    "fallback_attempt",
    "fallback_success",
    "fallback_failure",
}


def get_metrics_path() -> Path:
    """Return the local metrics file path."""

    return (
        Path(config.MONITORING_LOG_DIR)
        / config.MONITORING_LOG_FILE
    )


def record_event(
    event: str,
    duration_ms: float | None = None,
) -> None:
    """Record an operational event without personal information."""

    if not config.MONITORING_ENABLED:
        return

    if event not in ALLOWED_EVENTS:
        return

    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
    }

    if duration_ms is not None:
        record["duration_ms"] = round(duration_ms, 3)

    try:
        with _lock:

            path = get_metrics_path()

            path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            with path.open("a", encoding="utf-8") as file:
                file.write(json.dumps(record) + "\n")

    except OSError as error:

        logger.warning(
            "Monitoring write failed: %s",
            type(error).__name__,
        )