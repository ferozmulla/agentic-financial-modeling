from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

@dataclass
class WorkbookVersion:
    workbook_id: str
    version_id: str
    version_label: str
    total_sheets: int
    total_cells: int
    total_formulas: int
    named_ranges_json: str
    calc_properties_json: str
    created_at: datetime

@dataclass
class WorksheetModel:
    workbook_id: str
    version_id: str
    sheet_index: int
    sheet_name: str
    visibility: str
    tab_color_rgb: Optional[str]
    max_row: int
    max_col: int
    merged_ranges_json: str
    col_widths_json: str
    row_heights_json: str
    freeze_panes_coord: Optional[str]

@dataclass
class StyleModel:
    workbook_id: str
    version_id: str
    style_id: int
    number_format: Optional[str]
    font_json: str
    fill_json: str
    border_json: str
    alignment_json: str

@dataclass
class CellModel:
    workbook_id: str
    version_id: str
    sheet_name: str
    cell_coord: str
    row_num: int
    col_num: int
    data_type: str
    numeric_value: Optional[float] = None
    string_value: Optional[str] = None
    raw_formula: Optional[str] = None
    is_array_cse: bool = False
    has_external_link: bool = False
    style_id: int = 0
    semantic_role: str = "INPUT"

@dataclass
class ScenarioDelta:
    session_id: str
    workbook_id: str
    base_version_id: str
    sheet_name: str
    cell_coord: str
    row_num: int
    col_num: int
    delta_kind: str
    numeric_value: Optional[float] = None
    string_value: Optional[str] = None
    source_tool: str = "update_overrides"
    updated_at: datetime = field(default_factory=datetime.utcnow)

@dataclass
class AuditEvent:
    event_id: str
    session_id: str
    what_sheet: str
    what_coord: str
    what_change_type: str
    before_value: Optional[str] = None
    after_value: Optional[str] = None
    who_principal: str = "analyst"
    when_event_utc: datetime = field(default_factory=datetime.utcnow)
    why_context: str = ""
