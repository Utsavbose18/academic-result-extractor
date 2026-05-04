"""
analytics/visualizer.py
------------------------
Matplotlib / Plotly chart builders for academic performance analytics.
Returns Matplotlib Figure objects so Streamlit can render them natively.
Uses a SAP Fiori-inspired colour palette for visual consistency.
"""

from __future__ import annotations

import logging

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd

from config import (
    COLUMNS_TO_DROP_FOR_ANALYSIS,
    FAIL_LABEL,
    MARKS_COLUMN,
    NAME_COLUMN,
    PASS_LABEL,
    RESULT_COLUMN,
    TOP_N_PERFORMERS,
)

logger = logging.getLogger(__name__)

# ─── SAP Fiori Horizon colour tokens ─────────────────────────────────────────
_SAP_BLUE    = "#0070F2"
_SAP_GREEN   = "#30914C"
_SAP_RED     = "#BB0000"
_SAP_ORANGE  = "#E76500"
_SAP_PURPLE  = "#6A1C8A"
_SAP_TEAL    = "#0B6E4F"
_SAP_GREY_BG = "#F5F6F7"
_SAP_TEXT    = "#32363A"

_PALETTE = [_SAP_BLUE, _SAP_GREEN, _SAP_ORANGE, _SAP_PURPLE, _SAP_TEAL,
            "#1B6CA8", "#3A7D44", "#C05200", "#7B2D8B", "#0E7A65"]

plt.rcParams.update({
    "font.family"       : "DejaVu Sans",
    "axes.spines.top"   : False,
    "axes.spines.right" : False,
    "axes.facecolor"    : _SAP_GREY_BG,
    "figure.facecolor"  : "white",
    "axes.labelcolor"   : _SAP_TEXT,
    "xtick.color"       : _SAP_TEXT,
    "ytick.color"       : _SAP_TEXT,
    "axes.titleweight"  : "bold",
    "axes.titlesize"    : 13,
    "axes.labelsize"    : 11,
})


# ─── Helper ───────────────────────────────────────────────────────────────────
def _extract_numeric(series: pd.Series) -> pd.Series:
    """Coerce a Series to numeric, ignoring non-numeric tokens."""
    return pd.to_numeric(
        series.astype(str).str.extract(r"(\d+\.?\d*)")[0],
        errors="coerce",
    )


# ─── Chart 1 — Subject-wise mean marks (horizontal bar) ─────────────────────
def plot_subject_means(df: pd.DataFrame) -> plt.Figure:
    """
    Bar chart of mean marks per subject.

    *df* must contain subject columns only (non-subject columns must be
    dropped before calling).
    """
    work = df.copy()
    cols_to_drop = [c for c in COLUMNS_TO_DROP_FOR_ANALYSIS if c in work.columns]
    work.drop(columns=cols_to_drop, inplace=True)

    means: dict[str, float] = {}
    for col in work.columns:
        numeric = _extract_numeric(work[col])
        if numeric.notna().any():
            means[str(col)] = float(numeric.mean())

    if not means:
        logger.warning("No numeric subject data found for mean chart.")
        fig, ax = plt.subplots()
        ax.text(0.5, 0.5, "No data", ha="center", va="center")
        return fig

    subjects = list(means.keys())
    values   = list(means.values())
    colours  = [_PALETTE[i % len(_PALETTE)] for i in range(len(subjects))]

    fig, ax = plt.subplots(figsize=(10, max(4, len(subjects) * 0.55)))
    bars = ax.barh(subjects, values, color=colours, height=0.6, zorder=3)

    ax.set_xlabel("Mean Marks", fontsize=11)
    ax.set_title("Subject-wise Mean Marks", pad=14)
    ax.set_xlim(0, max(values) * 1.18)
    ax.grid(axis="x", linestyle="--", alpha=0.4, zorder=0)

    for bar, val in zip(bars, values):
        ax.text(
            bar.get_width() + max(values) * 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"{val:.1f}", va="center", fontsize=9, color=_SAP_TEXT,
        )

    fig.tight_layout()
    return fig


# ─── Chart 2 — Pass / Fail donut ─────────────────────────────────────────────
def plot_pass_fail_pie(df: pd.DataFrame) -> tuple[plt.Figure, float, float]:
    """
    Donut chart showing pass / fail split.

    Returns
    -------
    tuple[Figure, pass_pct, fail_pct]
    """
    if RESULT_COLUMN not in df.columns:
        raise ValueError(f"Column '{RESULT_COLUMN}' not found in DataFrame.")

    pass_n = (df[RESULT_COLUMN].str.upper() == PASS_LABEL.upper()).sum()
    fail_n = (df[RESULT_COLUMN].str.upper() == FAIL_LABEL.upper()).sum()
    total  = pass_n + fail_n

    pass_pct = (pass_n / total * 100) if total else 0.0
    fail_pct = (fail_n / total * 100) if total else 0.0

    sizes  = [pass_n or 1e-9, fail_n or 1e-9]
    colours = [_SAP_GREEN, _SAP_RED]
    labels  = [f"Pass ({pass_pct:.1f}%)", f"Fail ({fail_pct:.1f}%)"]

    fig, ax = plt.subplots(figsize=(6, 5))
    wedges, _ = ax.pie(
        sizes,
        colors=colours,
        startangle=90,
        wedgeprops=dict(width=0.55, edgecolor="white", linewidth=2),
    )
    ax.legend(
        wedges, labels,
        loc="lower center", ncol=2, frameon=False,
        fontsize=10, bbox_to_anchor=(0.5, -0.05),
    )
    ax.set_title("Pass / Fail Distribution", pad=14)
    fig.tight_layout()
    return fig, pass_pct, fail_pct


# ─── Chart 3 — Top performers (vertical bar) ─────────────────────────────────
def plot_top_performers(df: pd.DataFrame, n: int = TOP_N_PERFORMERS) -> plt.Figure:
    """
    Vertical bar chart of the top-*n* students by marks obtained.
    """
    if MARKS_COLUMN not in df.columns or NAME_COLUMN not in df.columns:
        raise ValueError(
            f"DataFrame must contain '{NAME_COLUMN}' and '{MARKS_COLUMN}' columns."
        )

    work = df[[NAME_COLUMN, MARKS_COLUMN]].copy()
    work[MARKS_COLUMN] = _extract_numeric(work[MARKS_COLUMN])
    work.dropna(subset=[MARKS_COLUMN], inplace=True)
    top = work.nlargest(n, MARKS_COLUMN)

    fig, ax = plt.subplots(figsize=(max(6, n * 1.4), 5))
    colours = [_PALETTE[i % len(_PALETTE)] for i in range(len(top))]
    bars = ax.bar(top[NAME_COLUMN], top[MARKS_COLUMN], color=colours, width=0.55, zorder=3)

    ax.set_ylabel("Marks Obtained", fontsize=11)
    ax.set_title(f"Top {n} Performing Students", pad=14)
    ax.set_ylim(0, top[MARKS_COLUMN].max() * 1.18)
    ax.grid(axis="y", linestyle="--", alpha=0.4, zorder=0)
    plt.xticks(rotation=30, ha="right", fontsize=9)

    for bar in bars:
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + top[MARKS_COLUMN].max() * 0.01,
            f"{int(bar.get_height())}",
            ha="center", fontsize=9, color=_SAP_TEXT,
        )

    fig.tight_layout()
    return fig
