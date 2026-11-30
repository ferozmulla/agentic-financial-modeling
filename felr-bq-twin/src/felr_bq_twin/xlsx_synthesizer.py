"""Path-safe pure-BigQuery OpenXML (.xlsx) synthesizer helpers template with cell override highlighting."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import PatternFill

_SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9._\-]+$")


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
    session_id: str,
    output_filename: str,
    export_dir: Path,
    store: Any,
    seed_workbook_path: str | None = None,
) -> Path:
    """Synthesizes an overridden .xlsx workbook. Highlight overridden cells with soft amber #FDE68A."""
    if seed_workbook_path is None:
        seed_workbook_path = os.environ.get(
            "ONBOARD_SEED_WORKBOOK_PATH",
            "/workspace/.agent/job/input/Felr202409_remediated.xlsx"
        )
    
    target_path = resolve_contained_export_path(export_dir, output_filename)
    
    # Load seed workbook
    wb = openpyxl.load_workbook(seed_workbook_path)
    
    # Fetch session overrides
    overrides = store.get_session_deltas(session_id)
    
    # Apply and highlight overrides
    amber_fill = PatternFill(start_color="FDE68A", end_color="FDE68A", fill_type="solid")
    for (sheet_name, cell_coord), val_dict in overrides.items():
        if sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            try:
                # Apply new value
                new_val = val_dict.get("numeric_value")
                if new_val is None:
                    new_val = val_dict.get("string_value")
                
                ws[cell_coord].value = new_val
                ws[cell_coord].fill = amber_fill
            except Exception as exc:
                # Log or ignore invalid cell coordinate reference errors
                pass
                
    wb.save(target_path)
    return target_path
