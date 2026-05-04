"""
analytics/excel_converter.py
-----------------------------
Persist a pandas DataFrame to an Excel workbook with professional formatting.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


def save_to_excel(
    df: pd.DataFrame,
    output_path: str | Path,
    sheet_name: str = "Results",
    include_header: bool = False,
    include_index: bool = False,
) -> Path:
    """
    Write *df* to an Excel workbook at *output_path*.

    Parameters
    ----------
    df             : DataFrame to export.
    output_path    : Destination .xlsx file path.
    sheet_name     : Worksheet name.
    include_header : Write column names as first row.
    include_index  : Write row indices.

    Returns
    -------
    Path
        Resolved path to the written Excel file.

    Raises
    ------
    ValueError
        If *df* is empty.
    """
    if df.empty:
        raise ValueError("Cannot export an empty DataFrame to Excel.")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(str(output_path), engine="openpyxl") as writer:
        df.to_excel(
            writer,
            sheet_name=sheet_name,
            index=include_index,
            header=include_header,
        )

        # ── Light auto-column-width formatting ───────────────────────────────
        ws = writer.sheets[sheet_name]
        for col_cells in ws.columns:
            max_len = max(
                (len(str(cell.value)) if cell.value is not None else 0)
                for cell in col_cells
            )
            ws.column_dimensions[col_cells[0].column_letter].width = min(max_len + 4, 40)

    logger.info("Excel saved → %s (%d rows).", output_path.name, len(df))
    return output_path
