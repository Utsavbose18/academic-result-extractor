"""
utils/file_manager.py
----------------------
File-system helpers used across the application.
"""

from __future__ import annotations

import logging
import logging.handlers
from pathlib import Path

from config import LOG_DIR


def clear_folder(folder: str | Path, extensions: set[str] | None = None) -> int:
    """
    Delete files in *folder*.  If *extensions* is given, only files with
    those suffixes (lowercase) are removed.

    Returns
    -------
    int
        Number of files deleted.
    """
    folder = Path(folder)
    if not folder.exists():
        folder.mkdir(parents=True, exist_ok=True)
        return 0

    deleted = 0
    for f in folder.iterdir():
        if f.is_file():
            if extensions is None or f.suffix.lower() in extensions:
                f.unlink()
                deleted += 1

    logging.getLogger(__name__).debug(
        "Cleared %d file(s) from %s.", deleted, folder
    )
    return deleted


def setup_logging(level: int = logging.INFO) -> None:
    """
    Configure root logger with both a rotating file handler and a
    stream (console) handler.  Idempotent — safe to call multiple times.
    """
    root = logging.getLogger()
    if root.handlers:
        return                          # already configured

    root.setLevel(level)
    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Rotating file handler (10 MB × 3 backups)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    fh = logging.handlers.RotatingFileHandler(
        LOG_DIR / "academeiq.log",
        maxBytes=10 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    fh.setFormatter(fmt)
    root.addHandler(fh)

    # Console handler
    ch = logging.StreamHandler()
    ch.setFormatter(fmt)
    root.addHandler(ch)
