"""Path-safe pure-BigQuery OpenXML (.xlsx) synthesizer helpers."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import PatternFill

from .xlsx_compiler import CompiledWorkbook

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


def synthesize_workbook_from_db(
    wb: CompiledWorkbook,
    overrides: dict[tuple[str, str], Any],
    out_path: Path,
    write_only_subset: bool = False,
) -> None:
    """Recreate a multi-tab .xlsx workbook purely from DB data with amber highlights on overridden cells."""
    new_wb = openpyxl.Workbook()
    if new_wb.active:
        new_wb.remove(new_wb.active)

    highlight_fill = PatternFill(start_color="FDE68A", end_color="FDE68A", fill_type="solid")

    sheet_list = wb.sheet_names
    if write_only_subset and len(sheet_list) > 2:
        sheet_list = [s for s in ["Dashboard", "Margin", "KeyInputs"] if s in sheet_list][:2]

    for sh_name in sheet_list:
        ws = new_wb.create_sheet(title=sh_name)
        vals = wb.values_by_sheet.get(sh_name, {})
        forms = wb.formulas_by_sheet.get(sh_name, {})

        all_coords = set(vals.keys()) | set(forms.keys()) | {coord for sh, coord in overrides.keys() if sh == sh_name}
        for coord in all_coords:
            cell = ws[coord]
            
            if (sh_name, coord) in overrides:
                ov = overrides[(sh_name, coord)]
                val = ov.get("numeric_value") if isinstance(ov, dict) else ov
                cell.value = val
                cell.fill = highlight_fill
            else:
                if coord in forms:
                    cell.value = f"={forms[coord]}"
                elif coord in vals:
                    cell.value = vals[coord]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    new_wb.save(out_path)
