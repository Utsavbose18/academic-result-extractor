"""
preprocessing/binarization.py
------------------------------
Grayscale conversion + threshold binarization for scanned document images.
Soft-threshold keeps partial intensities above the cutoff — better for
documents with faint ink than a hard binary mask.
"""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
from PIL import Image, UnidentifiedImageError

from config import BinarizationConfig

logger = logging.getLogger(__name__)


def binarize_image(
    image: np.ndarray,
    cfg: BinarizationConfig | None = None,
) -> np.ndarray:
    """
    Binarize a grayscale image using a soft threshold.

    Pixels above *threshold* retain their original intensity;
    pixels at or below are zeroed.  This preserves ink gradients and
    avoids harshly clipping faint characters.

    Parameters
    ----------
    image : np.ndarray
        Grayscale uint8 image.
    cfg   : BinarizationConfig, optional

    Returns
    -------
    np.ndarray
        Binarized uint8 image.
    """
    if image is None:
        raise ValueError("binarize_image received a None image.")
    if cfg is None:
        cfg = BinarizationConfig()

    result = (image > cfg.threshold) * image
    return result.astype(np.uint8)


def process_folder_binarization(
    input_folder: str | Path,
    output_folder: str | Path,
    cfg: BinarizationConfig | None = None,
) -> list[str]:
    """
    Binarize every image in *input_folder* and write results to
    *output_folder*.

    Parameters
    ----------
    input_folder  : source directory.
    output_folder : destination directory.
    cfg           : BinarizationConfig hyperparameters.

    Returns
    -------
    list[str]
        Paths of successfully written output images.
    """
    if cfg is None:
        cfg = BinarizationConfig()

    input_folder  = Path(input_folder)
    output_folder = Path(output_folder)
    output_folder.mkdir(parents=True, exist_ok=True)

    valid_exts = {".png", ".jpg", ".jpeg", ".tiff", ".bmp"}
    image_files = [f for f in input_folder.iterdir()
                   if f.is_file() and f.suffix.lower() in valid_exts]

    if not image_files:
        logger.warning("No images found in %s", input_folder)
        return []

    results: list[str] = []
    for img_path in image_files:
        try:
            pil_img = Image.open(img_path).convert("L")        # force grayscale
            arr     = np.array(pil_img)
            binary  = binarize_image(arr, cfg)

            out_path = output_folder / f"binarized_{img_path.name}"
            Image.fromarray(binary).save(str(out_path))

            results.append(str(out_path))
            logger.info("Binarized → %s", out_path.name)
        except UnidentifiedImageError:
            logger.error("Not a valid image: %s — skipping.", img_path.name)
        except Exception as exc:                                # noqa: BLE001
            logger.error("Binarization failed for %s: %s", img_path.name, exc)

    logger.info(
        "Binarization complete: %d/%d images processed.",
        len(results), len(image_files),
    )
    return results
