from __future__ import annotations

import logging
import os
import sys
import traceback
from logging.handlers import RotatingFileHandler
from pathlib import Path


def log_directory() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home()))
    else:
        base = Path.home() / ".local" / "state"
    path = base / "IronCrow" / "MusicFrequencyStudio" / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def configure_logging() -> Path:
    path = log_directory() / "music_frequency_studio.log"
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    if not any(isinstance(handler, RotatingFileHandler) for handler in root.handlers):
        handler = RotatingFileHandler(path, maxBytes=2_000_000, backupCount=3, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))
        root.addHandler(handler)
    logging.getLogger("frequency_studio").info("Application logging initialized")
    return path


def write_fatal_error(exc_type: type[BaseException], exc: BaseException, tb) -> Path:
    path = log_directory() / "last_fatal_error.txt"
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    path.write_text(text, encoding="utf-8")
    logging.getLogger("frequency_studio").critical("Unhandled exception", exc_info=(exc_type, exc, tb))
    return path


def format_current_exception() -> str:
    return "".join(traceback.format_exception(*sys.exc_info()))
