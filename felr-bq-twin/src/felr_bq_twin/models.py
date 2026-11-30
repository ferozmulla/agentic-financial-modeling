from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class CellModel:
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
class StyleModel:
    style_id: int
    number_format: Optional[str] = None
    font_json: str = "{}"
    fill_json: str = "{}"
    border_json: str = "{}"
    alignment_json: str = "{}"


@dataclass
class ScenarioDeltaModel:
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
    source_tool: str = "mcp_tool"
    updated_at: str = ""
