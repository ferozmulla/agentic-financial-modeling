"""Data models and structures representing the Digital Twin state and updates."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class CellSnapshot:
    """Snapshot of a single compiled cell from BigQuery/Excel."""

    sheet_name: str
    cell_coord: str
    row_num: int
    col_num: int
    data_type: str
    numeric_value: float | None = None
    string_value: str | None = None
    raw_formula: str | None = None
    is_array_cse: bool = False
    has_external_link: bool = False
    style_id: int = 0
    semantic_role: str = "INPUT"


@dataclass
class ScenarioDelta:
    """User-supplied overrides or regime shocks staged for a session."""

    session_id: str
    sheet_name: str
    cell_coord: str
    row_num: int
    col_num: int
    delta_kind: str  # USER_OVERRIDE, REGIME_SHOCK, RESET_TOMBSTONE
    numeric_value: float | None = None
    string_value: str | None = None
    source_tool: str = "mcp_server"
    updated_at: str = ""


@dataclass
class AuditEvent:
    """4-Ws Governance ledger record (Who, What, When, Why)."""

    event_id: str
    session_id: str
    what_sheet: str
    what_coord: str
    what_change_type: str
    before_value: str | None = None
    after_value: str | None = None
    who_principal: str = "analyst"
    when_event_utc: str = ""
    why_context: str = ""
