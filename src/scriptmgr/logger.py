"""
Logger for Script Manager (sm).
Records every significant action to a daily rotating log file
in a simple, human-readable format.

Format per line:
    [YYYY-MM-DD HH:MM:SS] LEVEL  command :: message
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

from .paths import LOGS_FOLDER


# Log file path
def _log_file() -> Path:
    """Return a date-stamped log file path (one file per day)."""
    date_str = datetime.now().strftime("%Y-%m-%d")
    return LOGS_FOLDER / f"sm-{date_str}.log"


# Log format
class _SmFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        ts = datetime.fromtimestamp(record.created).strftime("%Y-%m-%d %H:%M:%S")
        level = record.levelname.ljust(8)
        return f"[{ts}] {level} {record.getMessage()}"


# Module-level logger setup
_logger = logging.getLogger("sm")
_logger.setLevel(logging.DEBUG)

_handler = logging.FileHandler(_log_file(), encoding="utf-8")
_handler.setFormatter(_SmFormatter())
_logger.addHandler(_handler)

# Silence propagation to the root logger (avoids double-printing)
_logger.propagate = False

def log(command: str, message: str, level: str = "info") -> None:
    """
    Record an action.

    Args:
        command: The sm sub-command being executed (e.g. "save", "add").
        message: A short description of what happened.
        level:   "info" | "warning" | "error" (default "info").
    """
    full_message = f"{command} :: {message}"
    {
        "info":    _logger.info,
        "warning": _logger.warning,
        "error":   _logger.error,
    }.get(level, _logger.info)(full_message)