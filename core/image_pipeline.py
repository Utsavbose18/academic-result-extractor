"""
core/image_pipeline.py
-----------------------
Orchestrates the four-stage image pre-processing pipeline:
  1. Grid / ruling-line removal
  2. Binarization (grayscale + soft threshold)
  3. Skew correction
  4. Bilateral noise filtering

Each stage clears its output folder before writing, ensuring idempotency
across multiple runs on the same session.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Callable

from config import PATHS, PipelineConfig
from preprocessing import (
    process_folder_bilateral,
    process_folder_binarization,
    process_folder_grid,
    process_folder_skew,
)

logger = logging.getLogger(__name__)


def _clear_folder(folder: Path) -> None:
    """Remove all regular files inside *folder* (non-recursive)."""
    if folder.exists():
        for f in folder.iterdir():
            if f.is_file():
                f.unlink()
    else:
        folder.mkdir(parents=True, exist_ok=True)


def run_preprocessing_pipeline(
    input_folder: str | Path,
    cfg: PipelineConfig | None = None,
    progress_callback: Callable[[str, float], None] | None = None,
) -> Path:
    """
    Run the complete image pre-processing pipeline and return the path to
    the final denoised images ready for OCR.

    Parameters
    ----------
    input_folder      : Folder containing raw images (after PDF conversion).
    cfg               : PipelineConfig — all stage hyperparameters.
    progress_callback : Optional ``(message, fraction)`` callback for UI progress.

    Returns
    -------
    Path
        Directory of final processed images (bilateral noise-filtered).
    """
    if cfg is None:
        cfg = PipelineConfig()

    def _progress(msg: str, pct: float) -> None:
        logger.info("[%.0f%%] %s", pct * 100, msg)
        if progress_callback:
            progress_callback(msg, pct)

    input_folder = Path(input_folder)

    # ── Stage 1: Grid removal ────────────────────────────────────────────────
    grid_out = PATHS["grid_remove"]
    _clear_folder(grid_out)
    _progress("Removing grid lines…", 0.10)
    process_folder_grid(input_folder, grid_out, cfg.grid)

    # ── Stage 2: Binarization ────────────────────────────────────────────────
    bin_out = PATHS["gray_scale"]
    _clear_folder(bin_out)
    _progress("Binarizing images…", 0.35)
    process_folder_binarization(grid_out, bin_out, cfg.binarize)

    # ── Stage 3: Skew correction ─────────────────────────────────────────────
    skew_out = PATHS["skew"]
    _clear_folder(skew_out)
    _progress("Correcting skew…", 0.60)
    process_folder_skew(bin_out, skew_out, cfg.skew)

    # ── Stage 4: Bilateral denoising ─────────────────────────────────────────
    noise_out = PATHS["noise"]
    _clear_folder(noise_out)
    _progress("Applying bilateral filter…", 0.85)
    process_folder_bilateral(skew_out, noise_out, cfg.bilateral)

    _progress("Pre-processing complete.", 1.0)
    logger.info("Pipeline finished. Output → %s", noise_out)
    return noise_out
