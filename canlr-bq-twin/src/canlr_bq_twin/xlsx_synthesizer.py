"""Path-safe pure-BigQuery OpenXML (.xlsx) synthesizer helpers."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import PatternFill

_SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9._\-]+$")
logger = logging.getLogger(__name__)


def sanitize_export_filename(raw_name: str, suffix: str = ".xlsx") -> str:
    """Sanitize export filename to prevent path traversal and header injection."""
    base = Path(raw_name).name.strip()
    stem = re.sub(r"[^A-Za-z0-9._\-]+", "_", base)
    if not stem.lower().endswith(suffix):
        stem = f"{stem}{suffix}"
    if not _SAFE_FILENAME_RE.match(stem) or ".." in stem:
        raise ValueError(f"Invalid export filename: {raw_name!r}")
    return stem


def resolve_contained_export_path(export_dir: Path, filename: str) -> Path:
    """Verify resolved target path stays strictly inside `export_dir`."""
    safe_name = sanitize_export_filename(filename)
    root = export_dir.resolve()
    root.mkdir(parents=True, exist_ok=True)
    candidate = (root / safe_name).resolve()
    if candidate.parent != root:
        raise ValueError("Export path escaped export directory")
    return candidate


def synthesize_workbook(
    source_path: Path,
    target_path: Path,
    overlays: dict[tuple[str, str], Any],
) -> None:
    """Synthesize a path-safe workbook, applying overlays and highlighting with #FDE68A."""
    logger.info(f"Synthesizing workbook from {source_path} to {target_path}...")
    
    # Load the workbook in normal mode to apply overlays
    wb = openpyxl.load_workbook(source_path)
    
    yellow_fill = PatternFill(
        start_color="FDE68A",
        end_color="FDE68A",
        fill_type="solid"
    )

    for (sheet_name, coord), val in overlays.items():
        if sheet_name not in wb.sheetnames:
            logger.warning(f"Sheet {sheet_name} not found in workbook during export. Skipping overlay.")
            continue
            
        ws = wb[sheet_name]
        try:
            # extract value if dict
            real_val = val
            if isinstance(val, dict):
                real_val = val.get("numeric_value") if val.get("numeric_value") is not None else val.get("string_value")
            
            # Apply value and highlight override with #FDE68A
            ws[coord] = real_val
            ws[coord].fill = yellow_fill
            logger.debug(f"Applied overlay to {sheet_name}!{coord} = {real_val}")
        except Exception as e:
            logger.warning(f"Could not apply overlay to {sheet_name}!{coord}: {e}")

    # Save compiled workbook to path
    target_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(target_path)
    wb.close()
    logger.info(f"Successfully synthesized and saved workbook to {target_path}")
