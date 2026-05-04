"""
preprocessing/bilateral.py
--------------------------
Bilateral filter denoising for scanned academic document images.
Preserves edges while smoothing noise — ideal for OCR pre-processing.
"""

from __future__ import annotations

import logging
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import cv2
import numpy as np

from config import BilateralConfig

logger = logging.getLogger(__name__)


def denoise_image(
    image: np.ndarray,
    cfg: BilateralConfig | None = None,
) -> np.ndarray:
    """
    Apply bilateral filter to a grayscale or colour image.

    Parameters
    ----------
    image : np.ndarray
        Input image (uint8 or float32).
    cfg   : BilateralConfig, optional
        Hyperparameters; uses defaults if omitted.

    Returns
    -------
    np.ndarray
        Denoised uint8 image.

    Raises
    ------
    ValueError
        If image is None or has an unsupported dtype.
    """
    if image is None:
        raise ValueError("denoise_image received a None image.")
    if cfg is None:
        cfg = BilateralConfig()

    img_f32 = image.astype(np.float32)
    denoised = cv2.bilateralFilter(img_f32, cfg.d, cfg.sigma_color, cfg.sigma_space)
    return denoised.astype(np.uint8)


def _process_single(input_path: Path, output_folder: Path, cfg: BilateralConfig) -> str:
    """Process one image file; returns a status string."""
    try:
        image = cv2.imread(str(input_path), cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise IOError(f"Could not read image: {input_path}")

        result = denoise_image(image, cfg)

        out_path = output_folder / f"denoised_{input_path.name}"
        cv2.imwrite(str(out_path), result)
        logger.info("Bilateral filter applied → %s", out_path.name)
        return str(out_path)
    except Exception as exc:                        # noqa: BLE001
        logger.error("Bilateral filter failed for %s: %s", input_path.name, exc)
        raise


def process_folder_bilateral(
    input_folder: str | Path,
    output_folder: str | Path,
    cfg: BilateralConfig | None = None,
    max_workers: int = 4,
) -> list[str]:
    """
    Apply bilateral denoising to every image in *input_folder* and save
    results to *output_folder*.

    Parameters
    ----------
    input_folder  : path to source images.
    output_folder : path where denoised images are written.
    cfg           : BilateralConfig hyperparameters.
    max_workers   : Thread-pool size.

    Returns
    -------
    list[str]
        Paths of successfully written output images.
    """
    if cfg is None:
        cfg = BilateralConfig()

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
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(_process_single, fp, output_folder, cfg): fp
            for fp in image_files
        }
        for future in as_completed(futures):
            try:
                results.append(future.result())
            except Exception as exc:                # noqa: BLE001
                logger.error("Worker error: %s", exc)

    logger.info(
        "Bilateral filtering complete: %d/%d images processed.",
        len(results), len(image_files),
    )
    return results
