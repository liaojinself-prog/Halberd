"""Minimal logging setup, idempotent across imports."""

from __future__ import annotations

import logging
import os
import sys

_CONFIGURED = False


def get_logger(name: str = "halberd") -> logging.Logger:
    """Return a configured logger (stdout handler, level from env)."""
    global _CONFIGURED
    if not _CONFIGURED:
        level = os.environ.get("HALBERD_LOG_LEVEL", "INFO").upper()
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)s | %(message)s", "%H:%M:%S")
        )
        root = logging.getLogger("halberd")
        root.handlers.clear()
        root.addHandler(handler)
        root.setLevel(getattr(logging, level, logging.INFO))
        root.propagate = False
        _CONFIGURED = True
    return logging.getLogger(name if name.startswith("halberd") else f"halberd.{name}")
