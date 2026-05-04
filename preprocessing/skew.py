"""
preprocessing/skew.py
---------------------
Projection-profile-based skew detection and correction.
Rotates the image to the angle that maximises horizontal text alignment,
improving OCR accuracy on scanned sheets.
"""

from __future__ import annotations

import logging
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import interpolation as inter

from config import SkewConfig

logger = logging.getLogger(__name__)


def _projection_score(binary_arr: np.ndarray, angle: float) -> float:
    """
    Rotate *binary_arr* by *angle* degrees and return the variance of
    horizontal projections.  Higher variance ↔ better text alignment.
    """
    rotated   = inter.rotate(binary_arr, angle, reshape=False, order=0)
    histogram = np.sum(rotated, axis=1, dtype=float)
    return float(np.sum((histogram[1:] - histogram[:-1]) ** 2))


def correct_skew(
    image: np.ndarray,
    cfg: SkewConfig | None = None,
) -> tuple[float, np.ndarray]:
    """
    Detect and correct skew in *image*.

    Parameters
    ----------
    image : np.ndarray
        BGR or grayscale uint8 image.
    cfg   : SkewConfig, optional

    Returns
    -------
    tuple[float, np.ndarray]
        (best_angle_degrees, deskewed_image)

    Raises
    ------
    ValueError
        If *image* is None or cannot be converted to grayscale.
    """
    if image is None:
        raise ValueError("correct_skew received a None image.")
    if cfg is None:
        cfg = SkewConfig()

    # ── Convert to binary thresholded mask ───────────────────────────────────
    if image.ndim == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image.copy()

    _, thresh = cv2.threshold(
        gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )

    # ── Sweep angles and score ────────────────────────────────────────────────
    angles = np.arange(-cfg.limit, cfg.limit + cfg.delta, cfg.delta)
    scores = [_projection_score(thresh, a) for a in angles]
    best_angle = float(angles[int(np.argmax(scores))])

    # ── Rotate image ─────────────────────────────────────────────────────────
    (h, w) = image.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, best_angle, 1.0)
    rotated = cv2.warpAffine(
        image, M, (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )

    logger.debug("Skew corrected by %.1f°", best_angle)
    return best_angle, rotated


def process_folder_skew(
    input_folder: str | Path,
    output_folder: str | Path,
    cfg: SkewConfig | None = None,
) -> list[str]:
    """
    Apply skew correction to every image in *input_folder* and write to
    *output_folder*.

    Returns
    -------
    list[str]
        Paths of successfully written output images.
    """
    if cfg is None:
        cfg = SkewConfig()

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
            image = cv2.imread(str(img_path))
            if image is None:
                raise IOError(f"Could not read: {img_path}")

            angle, rotated = correct_skew(image, cfg)

            out_path = output_folder / f"rotated_{img_path.name}"
            cv2.imwrite(str(out_path), rotated)

            results.append(str(out_path))
            logger.info("Skew corrected (%.1f°) → %s", angle, out_path.name)
        except Exception as exc:                                # noqa: BLE001
            logger.error("Skew correction failed for %s: %s", img_path.name, exc)

    logger.info(
        "Skew correction complete: %d/%d images processed.",
        len(results), len(image_files),
    )
    return results
