"""
core/ocr_engine.py
-------------------
Tesseract OCR wrapper.  Extracts text from pre-processed images and writes
a raw transcript to disk.  Supports per-image confidence logging.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pytesseract
from PIL import Image

from config import OCRConfig, TESSERACT_CMD

logger = logging.getLogger(__name__)

# ─── Configure Tesseract binary path ─────────────────────────────────────────
pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD


def extract_text_from_image(
    image_path: str | Path,
    cfg: OCRConfig | None = None,
) -> str:
    """
    Run Tesseract OCR on a single image file.

    Parameters
    ----------
    image_path : Path to an image file.
    cfg        : OCRConfig — language + engine config string.

    Returns
    -------
    str
        Extracted text (may be empty if the image contains no legible text).

    Raises
    ------
    FileNotFoundError
        If *image_path* does not exist.
    pytesseract.TesseractNotFoundError
        If the Tesseract binary cannot be located.
    """
    if cfg is None:
        cfg = OCRConfig()

    img_path = Path(image_path)
    if not img_path.exists():
        raise FileNotFoundError(f"Image not found: {img_path}")

    image = Image.open(img_path)
    text  = pytesseract.image_to_string(image, lang=cfg.lang, config=cfg.config)
    logger.debug("OCR extracted %d chars from %s", len(text), img_path.name)
    return text


def extract_text_from_folder(
    input_folder: str | Path,
    output_txt_path: str | Path,
    cfg: OCRConfig | None = None,
) -> str:
    """
    Run OCR on every image in *input_folder* and concatenate the results
    into a single text file at *output_txt_path*.

    Parameters
    ----------
    input_folder    : Directory of pre-processed images.
    output_txt_path : Destination .txt file.
    cfg             : OCRConfig hyperparameters.

    Returns
    -------
    str
        Full extracted text (same content as written to file).
    """
    if cfg is None:
        cfg = OCRConfig()

    input_folder    = Path(input_folder)
    output_txt_path = Path(output_txt_path)
    output_txt_path.parent.mkdir(parents=True, exist_ok=True)

    valid_exts  = {".png", ".jpg", ".jpeg", ".tiff", ".bmp"}
    image_files = sorted(
        [f for f in input_folder.iterdir()
         if f.is_file() and f.suffix.lower() in valid_exts]
    )

    if not image_files:
        logger.warning("No images found in %s for OCR.", input_folder)
        output_txt_path.write_text("", encoding="utf-8")
        return ""

    full_text_parts: list[str] = []
    for img_path in image_files:
        try:
            text = extract_text_from_image(img_path, cfg)
            full_text_parts.append(text)
            logger.info("OCR processed: %s", img_path.name)
        except Exception as exc:                            # noqa: BLE001
            logger.error("OCR failed for %s: %s", img_path.name, exc)

    full_text = "\n".join(full_text_parts)
    output_txt_path.write_text(full_text, encoding="utf-8")

    logger.info(
        "OCR complete: %d images → %s (%d chars)",
        len(image_files), output_txt_path.name, len(full_text),
    )
    return full_text
