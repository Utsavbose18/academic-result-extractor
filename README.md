# 🎓 AcademeIQ — Intelligent Academic Data Automation Platform

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35%2B-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-4.9%2B-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)
![Tesseract](https://img.shields.io/badge/Tesseract_OCR-5.x-4285F4?style=for-the-badge&logo=google&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-30914C?style=for-the-badge)

**End-to-end automation of scanned academic result extraction, data structuring, and performance visualisation.**

[Features](#-features) · [Architecture](#-architecture) · [Installation](#-installation) · [Usage](#-usage) · [Configuration](#-configuration) · [Screenshots](#-screenshots)

</div>

---

## 🧭 Overview

AcademeIQ eliminates the manual, error-prone process of transcribing scanned mark-sheet PDFs into spreadsheets. It ingests a multi-page scanned result PDF, runs a 4-stage computer-vision pre-processing pipeline, extracts text via Tesseract OCR, structures the data into a clean Excel workbook, and presents rich analytics — all through a SAP Fiori-inspired web interface.

> **Built for**: Exam cells, university registrar offices, faculty coordinators, and EdTech platforms that deal with legacy scanned result documents.

---

## ✨ Features

### 📄 Intelligent PDF → Excel Pipeline
| Stage | Technology | Purpose |
|---|---|---|
| PDF Rasterisation | `pdf2image` + Poppler | High-DPI page rendering (300 DPI) |
| Grid Line Removal | OpenCV morphological ops | Erase table ruling that confuses OCR |
| Image Binarisation | NumPy soft-threshold | Separate text from background noise |
| Skew Correction | Projection-profile + SciPy | Straighten rotated/tilted scans |
| Bilateral Denoising | OpenCV bilateral filter | Smooth pixel noise while preserving edges |
| OCR Extraction | Tesseract LSTM engine | Character recognition with configurable PSM |
| Data Structuring | pandas + openpyxl | Clean, auto-column-width Excel output |

### 📊 Performance Analytics Dashboard
- **KPI Summary** — Total students, pass count, fail count, average marks, pass rate
- **Pass / Fail Donut Chart** — Visual class-level outcome distribution
- **Top N Performers Bar Chart** — Identify and celebrate achievers
- **Subject-wise Mean Marks** — Horizontal bar chart per subject for curriculum insight
- **Full Data Table** — Searchable, sortable, in-browser data viewer

### 🎨 SAP Fiori Horizon UI
- Production-grade shell bar, card layout, and KPI tiles
- Step-progress indicator for real-time pipeline visibility
- Responsive sidebar navigation
- Accessible colour palette with success/warning/error semantics

---

## 🏗 Architecture

```
academeiq/
│
├── app.py                        # Streamlit entry-point, UI layer
├── config.py                     # Centralised configuration & constants
├── requirements.txt
├── .gitignore
│
├── core/                         # High-level pipeline orchestration
│   ├── pdf_processor.py          # PDF → JPEG page images
│   ├── image_pipeline.py         # 4-stage preprocessing orchestrator
│   └── ocr_engine.py             # Tesseract OCR wrapper
│
├── preprocessing/                # Computer-vision modules
│   ├── grid.py                   # Morphological line removal
│   ├── binarization.py           # Grayscale + soft-threshold binarisation
│   ├── skew.py                   # Projection-profile deskew
│   └── bilateral.py              # Bilateral noise filter
│
├── analytics/                    # Data processing & visualisation
│   ├── data_cleaner.py           # OCR text → clean DataFrame
│   ├── excel_converter.py        # DataFrame → formatted .xlsx
│   └── visualizer.py             # Matplotlib charts (SAP Fiori palette)
│
├── utils/
│   └── file_manager.py           # Folder management + rotating logger
│
├── logs/                         # Auto-generated rotating log files
└── temp/                         # Runtime working directories (git-ignored)
    ├── inputdata/
    ├── grid_remove/
    └── preprocessing/
        ├── gray_scale/
        ├── skew/
        └── noise/
```

### Data Flow

```
PDF Upload
    │
    ▼
pdf_processor.py  ──► 300 DPI JPEG pages
    │
    ▼
preprocessing pipeline (image_pipeline.py)
    ├─ grid.py       →  ruling lines erased
    ├─ binarization  →  grayscale + thresholded
    ├─ skew.py       →  rotation corrected
    └─ bilateral.py  →  noise smoothed
    │
    ▼
ocr_engine.py  ──► raw text (extracted.txt)
    │
    ▼
data_cleaner.py  ──► cleaned lines → DataFrame
    │
    ▼
excel_converter.py  ──► Result.xlsx  ──► Download
    │
    ▼
visualizer.py  ──► Analytics Dashboard
```

---

## ⚙️ Installation

### Prerequisites

| Dependency | Version | Install |
|---|---|---|
| Python | 3.10+ | [python.org](https://python.org) |
| Tesseract OCR | 5.x | See below |
| Poppler | Latest | See below |

#### Tesseract OCR

**Ubuntu/Debian**
```bash
sudo apt update && sudo apt install -y tesseract-ocr tesseract-ocr-eng
```

**macOS**
```bash
brew install tesseract
```

**Windows**
Download and install from [UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki).
Default path: `C:\Program Files\Tesseract-OCR\tesseract.exe`

#### Poppler

**Ubuntu/Debian**
```bash
sudo apt install -y poppler-utils
```

**macOS**
```bash
brew install poppler
```

**Windows**
Download from [poppler releases](https://github.com/oschwartz10612/poppler-windows/releases).

---

### Application Setup

```bash
# 1. Clone the repository
git clone https://github.com/your-org/academeiq.git
cd academeiq

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. (Optional) Override binary paths via environment variables
export TESSERACT_CMD="/usr/bin/tesseract"     # or set in .env
export POPPLER_PATH="/usr/bin"                # Linux default, can omit

# 5. Launch the application
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## 🚀 Usage

### PDF → Excel Conversion

1. In the sidebar, select **"📄 PDF → Excel Conversion"**
2. Upload your scanned result PDF via the file uploader
3. Click **"⚡ Process & Convert"**
4. Monitor the step indicator and live progress bar
5. Preview extracted pages (thumbnail gallery)
6. Download the generated `Result.xlsx`

### Performance Analytics

1. In the sidebar, select **"📊 Performance Analytics"**
2. Upload your structured Excel file (e.g., output from the conversion step, or any result sheet with the correct schema)
3. KPI tiles, charts, and data tables render automatically

**Expected Excel schema:**

| Column | Description |
|---|---|
| `USN` | University Seat Number |
| `NAME` | Student name |
| `<SUBJECT>` | Marks per subject (one column each) |
| `TOTAL` | Total marks possible |
| `OBTAINED` | Marks obtained |
| `RESULT` | "PASS" or "FAIL" |

---

## 🔧 Configuration

All tunable parameters live in `config.py`. Override using environment variables where applicable.

```python
# config.py — key settings

TESSERACT_CMD = "tesseract"          # env: TESSERACT_CMD
POPPLER_PATH  = None                 # env: POPPLER_PATH (None = system PATH)

BilateralConfig:
    d           = -1   # diameter (-1 = auto)
    sigma_color = 25
    sigma_space = 25

BinarizationConfig:
    threshold   = 128  # 0–255, higher = stricter

SkewConfig:
    delta = 1          # angle step (°)
    limit = 5          # search range ±limit°

GridConfig:
    h_kernel_w = 40    # horizontal line detection width
    v_kernel_h = 40    # vertical line detection height

OCRConfig:
    lang   = "eng"
    config = "--oem 3 --psm 6"   # LSTM + uniform block
```

---

## 🧪 Running Tests

```bash
pip install pytest
pytest tests/ -v
```

---

## 📈 Technical Highlights

- **Concurrency** — Bilateral filtering uses `ThreadPoolExecutor` for parallel image processing
- **Idempotency** — Each pipeline run clears its working directories before executing, preventing stale data contamination
- **Typed API** — Full Python type hints throughout; `dataclass`-based config objects
- **Structured Logging** — Rotating log files (`10 MB × 3 backups`) with millisecond timestamps
- **Error Isolation** — Every stage catches, logs, and re-raises exceptions without crashing the UI
- **SAP Fiori Design System** — CSS custom properties, shell bar, KPI tiles, step rail, badge components

---

## 🛣 Roadmap

- [ ] Multi-language OCR support (Hindi, Kannada, Tamil)
- [ ] Batch multi-PDF processing with queue management
- [ ] REST API layer (FastAPI) for headless integration
- [ ] Docker containerisation + Kubernetes Helm chart
- [ ] AI-assisted column-mapping for non-standard result formats
- [ ] Historical trend analysis across multiple semesters

---

## 🤝 Contributing

Contributions are welcome! Please read `CONTRIBUTING.md` and open a PR against the `develop` branch.

```bash
# Install dev dependencies
pip install ruff mypy pytest

# Lint
ruff check .

# Type-check
mypy . --ignore-missing-imports
```

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">

**AcademeIQ** — Transforming scanned paper into actionable academic intelligence.

Made with ❤️ using Python · OpenCV · Tesseract · Streamlit

</div>
