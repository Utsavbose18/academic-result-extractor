"""
preprocessing/grid.py
---------------------
Morphological grid-line (ruling) removal from scanned table images.
Detects horizontal and vertical lines via structuring-element morphology,
then paints them white so OCR engines see only text.
"""

from __future__ import annotations

import logging
from pathlib import Path

import cv2
import numpy as np

from config import GridConfig

logger = logging.getLogger(__name__)


def remove_grid_lines(
    image: np.ndarray,
    cfg: GridConfig | None = None,
) -> np.ndarray:
    """
    Remove horizontal and vertical ruling lines from *image*.

    Parameters
    ----------
    image : np.ndarray
        BGR uint8 image (colour or grayscale).
    cfg   : GridConfig, optional

    Returns
    -------
    np.ndarray
        Image with grid lines erased (white-filled).

    Raises
    ------
    ValueError
        If *image* is None.
    """
    if image is None:
        raise ValueError("remove_grid_lines received a None image.")
    if cfg is None:
        cfg = GridConfig()

    # Ensure BGR for consistent contour drawing
    if image.ndim == 2:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)

    result = image.copy()
    gray   = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(
        gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )

    def _erase_lines(kernel_size: tuple[int, int]) -> None:
        kernel  = cv2.getStructuringElement(cv2.MORPH_RECT, kernel_size)
        opened  = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel,
                                   iterations=cfg.iterations)
        cnts, _ = cv2.findContours(opened, cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(result, list(cnts), -1, (255, 255, 255),
                         cfg.contour_thickness)

    _erase_lines((cfg.h_kernel_w, cfg.h_kernel_h))   # horizontal lines
    _erase_lines((cfg.v_kernel_w, cfg.v_kernel_h))   # vertical lines

    logger.debug("Grid lines removed from image (shape=%s).", image.shape)
    return result


def process_folder_grid(
    input_folder: str | Path,
    output_folder: str | Path,
    cfg: GridConfig | None = None,
) -> list[str]:
    """
    Remove grid lines from every image in *input_folder* and write to
    *output_folder*.

    Returns
    -------
    list[str]
        Paths of successfully written output images.
    """
    if cfg is None:
        cfg = GridConfig()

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

            cleaned = remove_grid_lines(image, cfg)

            out_path = output_folder / img_path.name
            cv2.imwrite(str(out_path), cleaned)

            results.append(str(out_path))
            logger.info("Grid removed → %s", out_path.name)
        except Exception as exc:                            # noqa: BLE001
            logger.error("Grid removal failed for %s: %s", img_path.name, exc)

    logger.info(
        "Grid removal complete: %d/%d images processed.",
        len(results), len(image_files),
    )
    return results
