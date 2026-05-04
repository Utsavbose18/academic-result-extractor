"""
analytics/data_cleaner.py
--------------------------
Clean raw OCR text and parse it into a structured pandas DataFrame.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import pandas as pd

from config import OCR_ROW_FILTER_INTERVAL

logger = logging.getLogger(__name__)

# ─── Regex ────────────────────────────────────────────────────────────────────
_NON_ALNUM_RE = re.compile(r"[^a-zA-Z0-9\s]")
_MULTI_SPACE_RE = re.compile(r"\s+")


def clean_raw_text(raw: str) -> list[str]:
    """
    Strip non-alphanumeric noise from OCR output and return non-empty lines.

    Parameters
    ----------
    raw : str
        Raw string from Tesseract OCR.

    Returns
    -------
    list[str]
        Cleaned, non-empty lines of text.
    """
    cleaned: list[str] = []
    for line in raw.splitlines():
        line = _NON_ALNUM_RE.sub(" ", line)
        line = _MULTI_SPACE_RE.sub(" ", line).strip()
        if line:
            cleaned.append(line)
    logger.debug("clean_raw_text: %d lines after cleaning.", len(cleaned))
    return cleaned


def build_dataframe(
    cleaned_lines: list[str],
    row_filter_interval: int = OCR_ROW_FILTER_INTERVAL,
) -> pd.DataFrame:
    """
    Split cleaned OCR lines into columns and assemble a DataFrame.

    A separator row appears every *row_filter_interval* rows in the OCR
    output; these are dropped before returning.

    Parameters
    ----------
    cleaned_lines       : Output of :func:`clean_raw_text`.
    row_filter_interval : Index interval at which separator rows appear.

    Returns
    -------
    pd.DataFrame
    """
    data: list[list[str]] = [line.split() for line in cleaned_lines]
    df = pd.DataFrame(data)

    # Drop separator rows (every Nth row, skipping index 0 = header)
    mask = (df.index == 0) | (df.index % row_filter_interval != 0)
    df = df[mask].reset_index(drop=True)

    logger.info("DataFrame built: %d rows × %d cols.", *df.shape)
    return df


def pipeline_text_to_dataframe(
    raw_text: str,
    row_filter_interval: int = OCR_ROW_FILTER_INTERVAL,
) -> pd.DataFrame:
    """Convenience wrapper: raw OCR text → clean DataFrame."""
    lines = clean_raw_text(raw_text)
    return build_dataframe(lines, row_filter_interval)


def save_cleaned_text(lines: list[str], output_path: str | Path) -> None:
    """Persist cleaned lines to a plain-text file."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")
    logger.info("Cleaned text saved → %s", output_path.name)
