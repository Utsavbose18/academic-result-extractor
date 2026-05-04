"""
config.py
---------
Centralized configuration for Academic Data Automation System.
All tunable constants and path definitions live here.
"""

import os
import platform
from dataclasses import dataclass, field
from pathlib import Path

# ─── Base Paths ──────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
TEMP_DIR = BASE_DIR / "temp"
LOG_DIR  = BASE_DIR / "logs"

# ─── Temp Pipeline Folders ────────────────────────────────────────────────────
PATHS = {
    "inputdata"  : TEMP_DIR / "inputdata",
    "grid_remove": TEMP_DIR / "grid_remove",
    "gray_scale" : TEMP_DIR / "preprocessing" / "gray_scale",
    "skew"       : TEMP_DIR / "preprocessing" / "skew",
    "noise"      : TEMP_DIR / "preprocessing" / "noise",
    "extracted"  : TEMP_DIR / "extracted.txt",
    "cleaned"    : TEMP_DIR / "listresult.txt",
    "output_xlsx": TEMP_DIR / "output.xlsx",
}

def ensure_dirs():
    """Create all required temp/log directories if they don't exist."""
    for p in PATHS.values():
        if p.suffix == "":          # it's a directory
            p.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)


# ─── Tesseract ────────────────────────────────────────────────────────────────
def _default_tesseract() -> str:
    if platform.system() == "Windows":
        return r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    return "tesseract"          # assumes it's on PATH for Linux/macOS

TESSERACT_CMD: str = os.getenv("TESSERACT_CMD", _default_tesseract())


# ─── Poppler ─────────────────────────────────────────────────────────────────
def _default_poppler() -> str | None:
    if platform.system() == "Windows":
        return r"C:\Users\utbab\poppler-25.11.0\Library\bin"
    return None                 # assume poppler on PATH

POPPLER_PATH: str | None = os.getenv("POPPLER_PATH", _default_poppler())


# ─── Image-Processing Hyperparameters ────────────────────────────────────────
@dataclass
class BilateralConfig:
    d: int            = -1      # Neighbourhood diameter (-1 = auto from sigma)
    sigma_color: int  = 25      # Filter sigma in color space
    sigma_space: int  = 25      # Filter sigma in coordinate space

@dataclass
class BinarizationConfig:
    threshold: int    = 128     # Pixel intensity cutoff

@dataclass
class SkewConfig:
    delta: int        = 1       # Angle step (degrees)
    limit: int        = 5       # Search range ±limit degrees

@dataclass
class GridConfig:
    h_kernel_w: int   = 40      # Horizontal line kernel width
    h_kernel_h: int   = 1
    v_kernel_w: int   = 1
    v_kernel_h: int   = 40
    iterations: int   = 2
    contour_thickness: int = 5

@dataclass
class OCRConfig:
    lang: str         = "eng"
    config: str       = "--oem 3 --psm 6"   # LSTM engine + assume uniform block

@dataclass
class PipelineConfig:
    bilateral  : BilateralConfig   = field(default_factory=BilateralConfig)
    binarize   : BinarizationConfig = field(default_factory=BinarizationConfig)
    skew       : SkewConfig        = field(default_factory=SkewConfig)
    grid       : GridConfig        = field(default_factory=GridConfig)
    ocr        : OCRConfig         = field(default_factory=OCRConfig)


# ─── Analytics ────────────────────────────────────────────────────────────────
COLUMNS_TO_DROP_FOR_ANALYSIS = ["USN", "NAME", "TOTAL", "OBTAINED", "RESULT"]
TOP_N_PERFORMERS              = 5
RESULT_COLUMN                 = "RESULT"
PASS_LABEL                    = "PASS"
FAIL_LABEL                    = "FAIL"
MARKS_COLUMN                  = "OBTAINED"
NAME_COLUMN                   = "NAME"

# Row-filter interval (every Nth row is a separator in the OCR output)
OCR_ROW_FILTER_INTERVAL       = 11


# ─── UI / Branding ────────────────────────────────────────────────────────────
APP_TITLE      = "AcademeIQ"
APP_SUBTITLE   = "Intelligent Academic Data Automation Platform"
APP_VERSION    = "2.0.0"
COMPANY_NAME   = "Academic Intelligence Suite"
