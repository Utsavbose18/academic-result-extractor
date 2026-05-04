"""
app.py
------
AcademeIQ — Intelligent Academic Data Automation Platform
Streamlit entry-point with SAP Fiori Horizon-inspired UI.

Run:
    streamlit run app.py
"""

from __future__ import annotations
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import io
import logging
import time
from pathlib import Path

import pandas as pd
import streamlit as st


from analytics.data_cleaner    import pipeline_text_to_dataframe, save_cleaned_text
from analytics.excel_converter import save_to_excel
from analytics.visualizer      import (
    plot_pass_fail_pie,
    plot_subject_means,
    plot_top_performers,
)
from config import (
    APP_SUBTITLE, APP_TITLE, APP_VERSION, COMPANY_NAME,
    PATHS, TOP_N_PERFORMERS, ensure_dirs,
)
from core.image_pipeline import run_preprocessing_pipeline
from core.ocr_engine     import extract_text_from_folder
from core.pdf_processor  import pdf_to_images
from utils.file_manager  import clear_folder, setup_logging

# ─── Boot ─────────────────────────────────────────────────────────────────────
setup_logging()
ensure_dirs()
logger = logging.getLogger(__name__)

# ─── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── SAP Fiori Horizon CSS ────────────────────────────────────────────────────
st.markdown(
    """
<style>
/* ── Google Font ──────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=72:wght@400;600;700&family=72+Mono&display=swap');

/* ── CSS Variables ────────────────────────────────── */
:root {
    --sap-brand:        #0070F2;
    --sap-brand-dark:   #0040B0;
    --sap-shell-bg:     #354A5E;
    --sap-shell-text:   #FFFFFF;
    --sap-bg:           #F5F6F7;
    --sap-surface:      #FFFFFF;
    --sap-border:       #D9D9D9;
    --sap-text:         #32363A;
    --sap-text-muted:   #6A6D70;
    --sap-success:      #30914C;
    --sap-warning:      #E76500;
    --sap-error:        #BB0000;
    --sap-info:         #0A6ED1;
    --sap-accent-1:     #0070F2;
    --sap-accent-2:     #30914C;
    --sap-accent-3:     #6A1C8A;
    --radius:           0.5rem;
    --shadow:           0 2px 8px rgba(0,0,0,0.10);
    --shadow-lg:        0 4px 24px rgba(0,0,0,0.14);
    --transition:       200ms cubic-bezier(0.4,0,0.2,1);
}

/* ── Global ───────────────────────────────────────── */
html, body, [class*="css"] {
    font-family: '72', 'Segoe UI', system-ui, sans-serif !important;
    color: var(--sap-text);
    background: var(--sap-bg) !important;
}

/* ── Shell Bar ────────────────────────────────────── */
.shell-bar {
    background: var(--sap-shell-bg);
    color: var(--sap-shell-text);
    padding: 0 2rem;
    height: 2.75rem;
    display: flex;
    align-items: center;
    gap: 1rem;
    margin: -1rem -1rem 1.5rem -1rem;
    box-shadow: 0 2px 4px rgba(0,0,0,0.25);
    position: sticky;
    top: 0;
    z-index: 999;
}
.shell-bar .brand { font-weight: 700; font-size: 1rem; letter-spacing: 0.01em; }
.shell-bar .version {
    background: rgba(255,255,255,0.15);
    padding: 0.1rem 0.5rem;
    border-radius: 1rem;
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.05em;
}

/* ── Cards ────────────────────────────────────────── */
.sap-card {
    background: var(--sap-surface);
    border: 1px solid var(--sap-border);
    border-radius: var(--radius);
    padding: 1.25rem 1.5rem;
    margin-bottom: 1rem;
    box-shadow: var(--shadow);
    transition: box-shadow var(--transition);
}
.sap-card:hover { box-shadow: var(--shadow-lg); }
.card-title {
    font-size: 1rem;
    font-weight: 700;
    color: var(--sap-text);
    margin-bottom: 0.75rem;
    padding-bottom: 0.5rem;
    border-bottom: 2px solid var(--sap-brand);
    display: flex;
    align-items: center;
    gap: 0.5rem;
}

/* ── KPI tiles ────────────────────────────────────── */
.kpi-row { display: flex; gap: 1rem; flex-wrap: wrap; margin-bottom: 1rem; }
.kpi-tile {
    flex: 1;
    min-width: 140px;
    background: var(--sap-surface);
    border: 1px solid var(--sap-border);
    border-radius: var(--radius);
    padding: 1rem 1.25rem;
    box-shadow: var(--shadow);
    border-top: 4px solid var(--sap-brand);
    text-align: center;
    transition: transform var(--transition), box-shadow var(--transition);
}
.kpi-tile:hover { transform: translateY(-2px); box-shadow: var(--shadow-lg); }
.kpi-value {
    font-size: 2rem;
    font-weight: 700;
    color: var(--sap-brand);
    line-height: 1.1;
}
.kpi-label { font-size: 0.78rem; color: var(--sap-text-muted); margin-top: 0.3rem; }
.kpi-tile.green  { border-top-color: var(--sap-success); }
.kpi-tile.green  .kpi-value { color: var(--sap-success); }
.kpi-tile.red    { border-top-color: var(--sap-error); }
.kpi-tile.red    .kpi-value { color: var(--sap-error); }
.kpi-tile.orange { border-top-color: var(--sap-warning); }
.kpi-tile.orange .kpi-value { color: var(--sap-warning); }

/* ── Status badges ────────────────────────────────── */
.badge {
    display: inline-block;
    padding: 0.15rem 0.55rem;
    border-radius: 1rem;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.03em;
}
.badge-info    { background: #E8F3FC; color: var(--sap-info); }
.badge-success { background: #F1FAF1; color: var(--sap-success); }
.badge-warning { background: #FEF4E8; color: var(--sap-warning); }
.badge-error   { background: #FBEAEA; color: var(--sap-error); }

/* ── Step indicator ───────────────────────────────── */
.step-rail {
    display: flex;
    align-items: center;
    gap: 0;
    margin-bottom: 1.5rem;
    overflow-x: auto;
}
.step-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    min-width: 90px;
    position: relative;
}
.step-item:not(:last-child)::after {
    content: '';
    position: absolute;
    top: 14px;
    left: 50%;
    width: 100%;
    height: 2px;
    background: var(--sap-border);
    z-index: 0;
}
.step-item.done:not(:last-child)::after { background: var(--sap-success); }
.step-item.active:not(:last-child)::after { background: var(--sap-brand); }
.step-circle {
    width: 28px;
    height: 28px;
    border-radius: 50%;
    border: 2px solid var(--sap-border);
    background: var(--sap-surface);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.72rem;
    font-weight: 700;
    z-index: 1;
    position: relative;
    transition: all var(--transition);
}
.step-item.done   .step-circle { background: var(--sap-success); border-color: var(--sap-success); color: white; }
.step-item.active .step-circle { background: var(--sap-brand);   border-color: var(--sap-brand);   color: white; box-shadow: 0 0 0 3px rgba(0,112,242,0.2); }
.step-label { font-size: 0.68rem; color: var(--sap-text-muted); margin-top: 0.3rem; text-align: center; }
.step-item.active .step-label { color: var(--sap-brand); font-weight: 600; }
.step-item.done   .step-label { color: var(--sap-success); }

/* ── Upload zone ──────────────────────────────────── */
[data-testid="stFileUploader"] {
    border: 2px dashed var(--sap-border) !important;
    border-radius: var(--radius) !important;
    background: #FAFAFA !important;
    transition: border-color var(--transition);
}
[data-testid="stFileUploader"]:hover {
    border-color: var(--sap-brand) !important;
    background: #EFF6FF !important;
}

/* ── Primary button ───────────────────────────────── */
.stButton > button[kind="primary"],
.stButton > button {
    background: var(--sap-brand) !important;
    color: white !important;
    border: none !important;
    border-radius: var(--radius) !important;
    font-weight: 600 !important;
    font-family: '72', sans-serif !important;
    padding: 0.5rem 1.5rem !important;
    transition: background var(--transition), transform var(--transition) !important;
}
.stButton > button:hover {
    background: var(--sap-brand-dark) !important;
    transform: translateY(-1px) !important;
}

/* ── Sidebar ──────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: var(--sap-surface) !important;
    border-right: 1px solid var(--sap-border) !important;
}
[data-testid="stSidebar"] .sidebar-nav-title {
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--sap-text-muted);
    padding: 0.75rem 0 0.3rem;
}

/* ── Data table ───────────────────────────────────── */
[data-testid="stDataFrame"] {
    border: 1px solid var(--sap-border) !important;
    border-radius: var(--radius) !important;
    overflow: hidden;
}

/* ── Progress bar ─────────────────────────────────── */
[data-testid="stProgress"] > div > div {
    background: var(--sap-brand) !important;
}

/* ── Alerts ───────────────────────────────────────── */
[data-testid="stAlert"][data-baseweb="notification"] {
    border-radius: var(--radius) !important;
    border-left-width: 4px !important;
}

/* ── Divider ──────────────────────────────────────── */
hr { border-color: var(--sap-border) !important; margin: 1rem 0 !important; }

/* ── Section heading ──────────────────────────────── */
.section-heading {
    font-size: 1.1rem;
    font-weight: 700;
    color: var(--sap-text);
    margin: 1.25rem 0 0.75rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
}
.section-heading::before {
    content: '';
    display: inline-block;
    width: 4px;
    height: 1.1rem;
    background: var(--sap-brand);
    border-radius: 2px;
}

/* ── Footer ───────────────────────────────────────── */
footer { visibility: hidden; }
.custom-footer {
    text-align: center;
    font-size: 0.72rem;
    color: var(--sap-text-muted);
    padding: 1.5rem 0 0.5rem;
    border-top: 1px solid var(--sap-border);
    margin-top: 2rem;
}
</style>
""",
    unsafe_allow_html=True,
)


# ─── Shell Bar ─────────────────────────────────────────────────────────────────
st.markdown(
    f"""
<div class="shell-bar">
    <span>🎓</span>
    <span class="brand">{APP_TITLE}</span>
    <span class="version">v{APP_VERSION}</span>
    <span style="flex:1"></span>
    <span style="font-size:0.78rem; opacity:0.7">{COMPANY_NAME}</span>
</div>
""",
    unsafe_allow_html=True,
)


# ─── Session state initialisation ─────────────────────────────────────────────
for key, default in {
    "pipeline_done" : False,
    "output_xlsx"   : None,
    "analytics_df"  : None,
    "active_tab"    : "convert",
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ═══════════════════════════════════════════════════════════════════════════════
# SIDEBAR — Navigation
# ═══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown(
        """
        <div style="text-align:center; padding: 0.5rem 0 1rem;">
            <div style="font-size:2.5rem;">🎓</div>
            <div style="font-weight:700; font-size:1.05rem; color:#32363A;">AcademeIQ</div>
            <div style="font-size:0.72rem; color:#6A6D70;">Academic Intelligence Platform</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()

    st.markdown('<div class="sidebar-nav-title">Navigation</div>', unsafe_allow_html=True)
    nav = st.radio(
        label="nav",
        options=["📄 PDF → Excel Conversion", "📊 Performance Analytics"],
        label_visibility="collapsed",
    )
    active_tab = "convert" if "PDF" in nav else "analytics"

    st.divider()
    st.markdown('<div class="sidebar-nav-title">System</div>', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div style="font-size:0.78rem; color:#6A6D70; line-height:1.8;">
            <div>Version: <b>{APP_VERSION}</b></div>
            <div>Engine: <b>Tesseract OCR</b></div>
            <div>Framework: <b>Streamlit</b></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 — PDF → Excel Conversion
# ═══════════════════════════════════════════════════════════════════════════════
if active_tab == "convert":
    # ── Page header ──────────────────────────────────────────────────────────
    st.markdown(
        f"""
        <div class="sap-card" style="background:linear-gradient(135deg,#EFF6FF 0%,#F5F6F7 100%);
             border-left:5px solid #0070F2;">
            <div style="font-size:1.35rem;font-weight:700;color:#0070F2;">📄 PDF → Excel Conversion</div>
            <div style="color:#6A6D70;margin-top:0.25rem;">
                Upload a scanned academic result PDF and extract structured data into Excel.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Pipeline step indicator ───────────────────────────────────────────────
    STEPS = ["Upload PDF", "Convert Pages", "Remove Grid", "Preprocess", "OCR", "Export"]
    step_html = '<div class="step-rail">'
    for i, label in enumerate(STEPS):
        cls = "done" if st.session_state.pipeline_done else ("active" if i == 0 else "")
        icon = "✓" if cls == "done" else str(i + 1)
        step_html += f"""
        <div class="step-item {cls}">
            <div class="step-circle">{icon}</div>
            <div class="step-label">{label}</div>
        </div>"""
    step_html += "</div>"
    st.markdown(step_html, unsafe_allow_html=True)

    # ── Upload ────────────────────────────────────────────────────────────────
    col_up, col_info = st.columns([2, 1])
    with col_up:
        st.markdown('<div class="card-title">📁 Upload Document</div>', unsafe_allow_html=True)
        uploaded_pdf = st.file_uploader(
            "Drop a PDF here or click to browse",
            type=["pdf"],
            help="Supported: scanned mark-sheet PDFs (multi-page).",
        )

    with col_info:
        st.markdown(
            """
            <div class="sap-card" style="height:100%;font-size:0.82rem;color:#6A6D70;">
                <div class="card-title">ℹ️ Requirements</div>
                <ul style="margin:0;padding-left:1.2rem;line-height:2;">
                    <li>PDF format (.pdf)</li>
                    <li>Scanned tabular result sheet</li>
                    <li>Legible text (min 200 DPI)</li>
                    <li>Supported layout: grid/table</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if uploaded_pdf is not None:
        # ── File info badge ────────────────────────────────────────────────
        file_size_kb = round(uploaded_pdf.size / 1024, 1)
        st.markdown(
            f"""
            <div style="display:flex;gap:0.75rem;align-items:center;margin:0.5rem 0 1rem;">
                <span class="badge badge-info">📄 {uploaded_pdf.name}</span>
                <span class="badge badge-info">💾 {file_size_kb} KB</span>
                <span class="badge badge-success">✓ Ready</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # ── Process button ─────────────────────────────────────────────────
        _, btn_col, _ = st.columns([1, 1, 1])
        with btn_col:
            run_btn = st.button("⚡ Process & Convert", use_container_width=True, type="primary")

        if run_btn:
            progress_bar  = st.progress(0.0)
            status_text   = st.empty()

            def _ui_progress(msg: str, pct: float) -> None:
                progress_bar.progress(pct)
                status_text.markdown(
                    f'<span class="badge badge-info">⏳ {msg}</span>',
                    unsafe_allow_html=True,
                )

            try:
                # Step 1 — PDF → images
                _ui_progress("Converting PDF pages to images…", 0.05)
                pdf_bytes  = uploaded_pdf.read()
                input_dir  = PATHS["inputdata"]
                clear_folder(input_dir)
                image_paths = pdf_to_images(pdf_bytes, input_dir, dpi=300)

                if not image_paths:
                    st.error("❌ No pages extracted. The PDF may be empty or corrupt.")
                    st.stop()

                # Preview thumbnails (collapsed)
                with st.expander(f"🖼️ Preview — {len(image_paths)} page(s) extracted", expanded=False):
                    thumb_cols = st.columns(min(len(image_paths), 4))
                    from PIL import Image as PILImage
                    for idx, (col, ip) in enumerate(zip(thumb_cols, image_paths[:4])):
                        with col:
                            img = PILImage.open(ip)
                            img.thumbnail((220, 300))
                            st.image(img, caption=f"Page {idx+1}", use_container_width=True)

                # Steps 2–5 — preprocessing pipeline
                final_dir = run_preprocessing_pipeline(
                    input_folder=input_dir,
                    progress_callback=_ui_progress,
                )

                # Step 6 — OCR
                _ui_progress("Running OCR engine…", 0.90)
                raw_text = extract_text_from_folder(final_dir, PATHS["extracted"])

                if not raw_text.strip():
                    st.error("❌ OCR produced no output. Check image quality or Tesseract config.")
                    st.stop()

                # Step 7 — Parse + clean
                _ui_progress("Parsing and cleaning extracted data…", 0.95)
                df = pipeline_text_to_dataframe(raw_text)
                save_cleaned_text(
                    raw_text.splitlines(),
                    PATHS["cleaned"],
                )

                # Step 8 — Excel
                _ui_progress("Generating Excel workbook…", 0.98)
                xlsx_path = save_to_excel(df, PATHS["output_xlsx"])

                progress_bar.progress(1.0)
                status_text.markdown(
                    '<span class="badge badge-success">✅ Pipeline complete!</span>',
                    unsafe_allow_html=True,
                )

                st.session_state.pipeline_done = True
                st.session_state.output_xlsx   = xlsx_path

                # ── Success card + download ────────────────────────────────
                st.markdown(
                    f"""
                    <div class="sap-card" style="border-left:5px solid #30914C;background:#F1FAF1;">
                        <div style="font-size:1rem;font-weight:700;color:#30914C;">
                            🎉 Conversion Successful
                        </div>
                        <div style="color:#6A6D70;margin-top:0.25rem;font-size:0.85rem;">
                            Extracted <b>{len(df)}</b> records across <b>{len(df.columns)}</b> columns
                            from <b>{len(image_paths)}</b> PDF page(s).
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                with open(xlsx_path, "rb") as fh:
                    st.download_button(
                        label="⬇️ Download Result.xlsx",
                        data=fh,
                        file_name="Result.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True,
                        type="primary",
                    )

                # ── Data preview ───────────────────────────────────────────
                st.markdown('<div class="section-heading">Data Preview</div>', unsafe_allow_html=True)
                st.dataframe(df.head(20), use_container_width=True, height=320)

            except Exception as exc:
                progress_bar.progress(0.0)
                st.error(f"❌ Pipeline failed: {exc}")
                logger.exception("Pipeline error: %s", exc)

    else:
        # ── Empty state ────────────────────────────────────────────────────
        st.markdown(
            """
            <div style="text-align:center; padding:3rem 1rem; color:#6A6D70;">
                <div style="font-size:3.5rem; margin-bottom:0.75rem;">📂</div>
                <div style="font-size:1rem; font-weight:600; margin-bottom:0.3rem;">No document uploaded</div>
                <div style="font-size:0.82rem;">Upload a scanned academic result PDF to begin extraction.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Performance Analytics
# ═══════════════════════════════════════════════════════════════════════════════
else:
    st.markdown(
        """
        <div class="sap-card" style="background:linear-gradient(135deg,#F0FBF4 0%,#F5F6F7 100%);
             border-left:5px solid #30914C;">
            <div style="font-size:1.35rem;font-weight:700;color:#30914C;">📊 Performance Analytics</div>
            <div style="color:#6A6D70;margin-top:0.25rem;">
                Upload a structured Excel result file to visualise academic performance metrics.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    uploaded_xlsx = st.file_uploader(
        "Upload Excel Result File (.xlsx)",
        type=["xlsx"],
        help="Must contain columns: USN, NAME, subject marks, TOTAL, OBTAINED, RESULT.",
    )

    if uploaded_xlsx is not None:
        try:
            df_raw: pd.DataFrame = pd.read_excel(uploaded_xlsx)
        except Exception as exc:
            st.error(f"❌ Cannot read Excel file: {exc}")
            st.stop()

        st.session_state.analytics_df = df_raw

    df_an: pd.DataFrame | None = st.session_state.analytics_df

    if df_an is not None:
        from config import MARKS_COLUMN, NAME_COLUMN, RESULT_COLUMN
        required_cols = {RESULT_COLUMN, MARKS_COLUMN, NAME_COLUMN}
        missing = required_cols - set(df_an.columns)

        if missing:
            st.warning(
                f"⚠️ Expected columns not found: **{', '.join(missing)}**. "
                "Analytics may be limited. Please verify your Excel schema."
            )

        total_students = len(df_an)

        # ── KPI bar ───────────────────────────────────────────────────────────
        pass_n = fail_n = 0
        if RESULT_COLUMN in df_an.columns:
            pass_n = (df_an[RESULT_COLUMN].str.upper() == "PASS").sum()
            fail_n = (df_an[RESULT_COLUMN].str.upper() == "FAIL").sum()

        avg_marks = 0.0
        if MARKS_COLUMN in df_an.columns:
            avg_marks = pd.to_numeric(
                df_an[MARKS_COLUMN].astype(str).str.extract(r"(\d+\.?\d*)")[0],
                errors="coerce",
            ).mean()

        st.markdown(
            f"""
            <div class="kpi-row">
                <div class="kpi-tile">
                    <div class="kpi-value">{total_students}</div>
                    <div class="kpi-label">Total Students</div>
                </div>
                <div class="kpi-tile green">
                    <div class="kpi-value">{pass_n}</div>
                    <div class="kpi-label">Passed</div>
                </div>
                <div class="kpi-tile red">
                    <div class="kpi-value">{fail_n}</div>
                    <div class="kpi-label">Failed</div>
                </div>
                <div class="kpi-tile orange">
                    <div class="kpi-value">{avg_marks:.1f}</div>
                    <div class="kpi-label">Avg. Marks Obtained</div>
                </div>
                <div class="kpi-tile">
                    <div class="kpi-value">{(pass_n/total_students*100):.0f}%</div>
                    <div class="kpi-label">Pass Rate</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.divider()

        # ── Charts row 1 ──────────────────────────────────────────────────────
        col_pie, col_top = st.columns([1, 1.4])

        with col_pie:
            st.markdown('<div class="section-heading">Pass / Fail Distribution</div>', unsafe_allow_html=True)
            if RESULT_COLUMN in df_an.columns:
                try:
                    fig_pie, pass_pct, fail_pct = plot_pass_fail_pie(df_an)
                    st.pyplot(fig_pie, use_container_width=True)
                except Exception as exc:
                    st.warning(f"Could not render pie chart: {exc}")
            else:
                st.info("RESULT column not found.")

        with col_top:
            st.markdown(
                f'<div class="section-heading">Top {TOP_N_PERFORMERS} Performers</div>',
                unsafe_allow_html=True,
            )
            if {MARKS_COLUMN, NAME_COLUMN}.issubset(df_an.columns):
                try:
                    fig_top = plot_top_performers(df_an, n=TOP_N_PERFORMERS)
                    st.pyplot(fig_top, use_container_width=True)
                except Exception as exc:
                    st.warning(f"Could not render top-performers chart: {exc}")
            else:
                st.info("NAME or OBTAINED column not found.")

        st.divider()

        # ── Subject mean chart ────────────────────────────────────────────────
        st.markdown('<div class="section-heading">Subject-wise Mean Marks</div>', unsafe_allow_html=True)
        try:
            fig_subj = plot_subject_means(df_an)
            st.pyplot(fig_subj, use_container_width=True)
        except Exception as exc:
            st.warning(f"Could not render subject chart: {exc}")

        st.divider()

        # ── Top-performers table ───────────────────────────────────────────────
        if {MARKS_COLUMN, NAME_COLUMN}.issubset(df_an.columns):
            st.markdown(
                f'<div class="section-heading">Top {TOP_N_PERFORMERS} Students — Detail</div>',
                unsafe_allow_html=True,
            )
            from analytics.visualizer import _extract_numeric
            work = df_an.copy()
            work[MARKS_COLUMN] = _extract_numeric(work[MARKS_COLUMN])
            top_table = (
                work.nlargest(TOP_N_PERFORMERS, MARKS_COLUMN)
                if MARKS_COLUMN in work.columns else work.head(TOP_N_PERFORMERS)
            )
            st.dataframe(top_table.reset_index(drop=True), use_container_width=True)

        st.divider()

        # ── Full dataset expander ─────────────────────────────────────────────
        with st.expander("📋 View Full Dataset", expanded=False):
            st.dataframe(df_an, use_container_width=True, height=400)

    else:
        # ── Empty state ────────────────────────────────────────────────────
        st.markdown(
            """
            <div style="text-align:center; padding:3rem 1rem; color:#6A6D70;">
                <div style="font-size:3.5rem; margin-bottom:0.75rem;">📊</div>
                <div style="font-size:1rem; font-weight:600; margin-bottom:0.3rem;">No data loaded</div>
                <div style="font-size:0.82rem;">
                    Upload an Excel result file above, or first convert a PDF on the 
                    <b>PDF → Excel</b> tab.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ─── Footer ───────────────────────────────────────────────────────────────────
st.markdown(
    f"""
    <div class="custom-footer">
        {APP_TITLE} {APP_VERSION} · {COMPANY_NAME} ·
        Built with Streamlit · Powered by Tesseract OCR & OpenCV
    </div>
    """,
    unsafe_allow_html=True,
)
