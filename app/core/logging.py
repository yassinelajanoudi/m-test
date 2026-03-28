from __future__ import annotations

import json
import logging
from typing import Any


def configure_logging(level: int = logging.INFO) -> None:
    """Configure a simple structured logger once for the process."""
    root = logging.getLogger("comic_localizer")
    if root.handlers:
        return

    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    root.addHandler(handler)
    root.setLevel(level)


def get_logger(name: str) -> logging.Logger:
    configure_logging()
    return logging.getLogger(f"comic_localizer.{name}")


def log_event(logger: logging.Logger, event: str, **payload: Any) -> None:
    message = {"event": event, **payload}
    logger.info(json.dumps(message, ensure_ascii=True, sort_keys=True))
