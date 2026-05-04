"""
core/pdf_processor.py
----------------------
Convert a PDF (file path or raw bytes) into JPEG images, one per page.
Returns paths to the saved images.
"""

from __future__ import annotations

import logging
from pathlib import Path

from pdf2image import convert_from_bytes, convert_from_path
from pdf2image.exceptions import PDFInfoNotInstalledError, PDFPageCountError

from config import POPPLER_PATH

logger = logging.getLogger(__name__)


def pdf_to_images(
    pdf_source: str | Path | bytes,
    output_folder: str | Path,
    dpi: int = 300,
    fmt: str = "JPEG",
) -> list[str]:
    """
    Convert every page of a PDF to a raster image.

    Parameters
    ----------
    pdf_source    : File path (str/Path) **or** raw bytes from an upload.
    output_folder : Directory where images will be saved.
    dpi           : Render resolution (300 recommended for OCR).
    fmt           : Image format — "JPEG" or "PNG".

    Returns
    -------
    list[str]
        Absolute paths to the generated image files, in page order.

    Raises
    ------
    PDFInfoNotInstalledError
        If Poppler is not found on the system.
    PDFPageCountError
        If the PDF is corrupt or password-protected.
    FileNotFoundError
        If *pdf_source* is a path that does not exist.
    """
    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)

    kwargs: dict = {"dpi": dpi, "fmt": fmt}
    if POPPLER_PATH:
        kwargs["poppler_path"] = POPPLER_PATH

    try:
        if isinstance(pdf_source, bytes):
            pages = convert_from_bytes(pdf_source, **kwargs)
        else:
            pdf_path = Path(pdf_source)
            if not pdf_path.exists():
                raise FileNotFoundError(f"PDF not found: {pdf_path}")
            pages = convert_from_path(str(pdf_path), **kwargs)
    except PDFInfoNotInstalledError as exc:
        logger.error("Poppler not found. Install poppler-utils. Detail: %s", exc)
        raise
    except PDFPageCountError as exc:
        logger.error("Cannot read PDF pages — file may be corrupt: %s", exc)
        raise

    ext = "jpg" if fmt.upper() == "JPEG" else fmt.lower()
    saved: list[str] = []
    for i, page in enumerate(pages, start=1):
        img_path = output_folder / f"page_{i:04d}.{ext}"
        page.save(str(img_path), fmt)
        saved.append(str(img_path))
        logger.info("Saved page %d → %s", i, img_path.name)

    logger.info("PDF conversion complete: %d page(s).", len(saved))
    return saved
