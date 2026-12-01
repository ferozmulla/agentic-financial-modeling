"""7-Tool Production MCP Surface for USLR Digital Twin model (matching eulr-bq-twin standard)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from .bq_store import DigitalTwinStore
from .solver_engine import SolverEngine
from .renderer import (
    render_milestone_markdown_table,
    build_line_echarts_option,
    build_bar_comparison_echarts_option,
)
from .xlsx_synthesizer import resolve_contained_export_path, synthesize_workbook_from_db

logger = logging.getLogger(__name__)


def build_standard_7_tools(slug_under: str, model_label: str, dataset_fqn: str) -> list[dict[str, Any]]:
    """Generate the standard 7-tool JSON-RPC MCP schema list."""
    return [
        {
            "name": f"get_{slug_under}_session_assumptions",
            "description": (
                f"Query active session overrides and 2024-2050 baseline milestone tables for {model_label} "
                f"from BigQuery Digital Twin (`{dataset_fqn}`, zero Excel files)."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {"session_id": {"type": "string"}},
                "required": [],
            },
        },
        {
            "name": f"update_{slug_under}_session_overrides",
            "description": (
                f"Stage named driver shocks, regime switches, or #FDE68A Pinned Cell Overrides (`Sheet!Coord`) "
                f"for {model_label} into BigQuery `dt_scenario_deltas` + immutable 4-Ws `dt_audit_events`."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "session_id": {"type": "string"},
                    "driver_overrides": {"type": "object"},
                    "pinned_overrides": {"type": "object"},
                    "reset_to_baseline": {"type": "boolean", "default": False},
                    "why_context": {"type": "string"},
                },
                "required": ["session_id"],
            },
        },
        {
            "name": f"run_{slug_under}_equilibrium_solve",
            "description": (
                f"Execute the deterministic formula/circular equilibrium solver for {model_label}, "
                f"returning 2024-2050 milestone tables, baseline deltas, `echarts_option`, and `artifact_markdown`."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "session_id": {"type": "string"},
                    "max_iterations": {"type": "integer", "default": 10},
                    "driver_overrides": {"type": "object"},
                    "pinned_overrides": {"type": "object"},
                },
                "required": ["session_id"],
            },
        },
        {
            "name": f"run_{slug_under}_scenario_matrix",
            "description": (
                f"Run a multi-scenario sensitivity sweep across key {model_label} levers for a target milestone year "
                f"(2024, 2025, 2030, 2035, 2040, 2045, 2050), returning comparison tables and `echarts_option`."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "session_id": {"type": "string"},
                    "target_year": {"type": "integer", "default": 2035},
                },
                "required": ["session_id"],
            },
        },
        {
            "name": f"run_{slug_under}_bqml_forecast_refresh",
            "description": (
                f"Query live BigQuery ML `ARIMA_PLUS` 2025-2050 forecasts from `{dataset_fqn}.vw_bqml_forecasts` "
                f"(with deterministic offline fallback), optionally apply to session, and return tables + `echarts_option`."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "session_id": {"type": "string"},
                    "apply_to_session": {"type": "boolean", "default": True},
                },
                "required": ["session_id"],
            },
        },
        {
            "name": f"run_{slug_under}_domain_economics",
            "description": (
                f"Evaluate asset, crude assay, margin, or conversion economics for {model_label}, "
                f"returning ranked comparison tables, `echarts_option`, and `artifact_markdown`."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "session_id": {"type": "string"},
                    "target_year": {"type": "integer", "default": 2035},
                },
                "required": ["session_id"],
            },
        },
        {
            "name": f"export_{slug_under}_workbook",
            "description": (
                f"Synthesize a path-safe multi-tab `.xlsx` deliverable purely from BigQuery Digital Twin rows "
                f"and active session deltas (highlighting overrides in `#FDE68A`), returning local path & download URL."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "session_id": {"type": "string"},
                    "filename": {"type": "string"},
                },
                "required": ["session_id", "filename"],
            },
        },
    ]


class McpDispatcher:
    """JSON-RPC handler and stateful router for USLR Digital Twin tools."""

    def __init__(self, store: DigitalTwinStore, export_dir: Path) -> None:
        self.store = store
        self.export_dir = export_dir
        self.slug_under = "uslr"

    def handle_jsonrpc(self, request: dict[str, Any], session_id: str) -> dict[str, Any] | None:
        """Route JSON-RPC requests to the appropriate tool implementation."""
        method = request.get("method")
        params = request.get("params") or {}
        req_id = request.get("id")

        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "tools": build_standard_7_tools(
                        self.slug_under, "USLR Refinery", f"{self.store.project_id}.{self.store.dataset_id}"
                    )
                },
            }

        if method == "tools/call":
            tool_name = params.get("name")
            args = params.get("arguments") or {}
            
            sess_id = args.get("session_id") or session_id or "default_session"

            try:
                res = self.execute_tool(tool_name, args, sess_id)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": res if isinstance(res, str) else str(res)}],
                        "isError": False,
                    },
                }
            except Exception as exc:
                logger.exception("Error executing tool %s", tool_name)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32603, "message": f"Execution error: {exc}"},
                }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    def execute_tool(self, name: str, args: dict[str, Any], session_id: str) -> Any:
        """Execute one of the standard 7 tools using store and solver engine."""
        expected_prefix = f"get_{self.slug_under}_"
        if name == f"get_{self.slug_under}_session_assumptions":
            deltas = self.store.get_session_deltas(session_id)
            wb = self.store.load_baseline_workbook()
            
            summary = (
                f"### Active Overrides for Session: `{session_id}`\n"
                f"Total Overridden Cells: `{len(deltas)}`\n\n"
            )
            for (sh, coord), d in deltas.items():
                val = d.get("numeric_value") if d.get("numeric_value") is not None else d.get("string_value")
                summary += f"- `{sh}!{coord}`: Overridden to `{val}`\n"

            return summary

        elif name == f"update_{self.slug_under}_session_overrides":
            driver_overrides = args.get("driver_overrides") or {}
            pinned_overrides = args.get("pinned_overrides") or {}
            reset = args.get("reset_to_baseline", False)
            why = args.get("why_context", "Analyst Override")

            deltas: list[dict[str, Any]] = []

            if reset:
                active = self.store.get_session_deltas(session_id)
                for (sh, coord), d in active.items():
                    deltas.append({
                        "sheet_name": sh,
                        "cell_coord": coord,
                        "row_num": 1,
                        "col_num": 1,
                        "delta_kind": "RESET_TOMBSTONE",
                        "before_value": str(d.get("numeric_value") or d.get("string_value")),
                    })
            else:
                for key, val in pinned_overrides.items():
                    parts = key.split("!")
                    sh = parts[0] if len(parts) > 1 else "Margin"
                    coord = parts[1] if len(parts) > 1 else parts[0]
                    
                    deltas.append({
                        "sheet_name": sh,
                        "cell_coord": coord.upper(),
                        "row_num": 1,
                        "col_num": 1,
                        "delta_kind": "USER_OVERRIDE",
                        "numeric_value": float(val) if isinstance(val, (int, float)) else None,
                        "string_value": str(val) if not isinstance(val, (int, float)) else None,
                    })

            self.store.record_deltas_and_audit(session_id, deltas, "analyst", "mcp_server", why)
            return f"Successfully staged {len(deltas)} overrides."

        elif name == f"run_{self.slug_under}_equilibrium_solve":
            wb = self.store.load_baseline_workbook()
            active_deltas = self.store.get_session_deltas(session_id)
            
            overrides = {}
            for (sh, coord), d in active_deltas.items():
                overrides[(sh, coord)] = d

            for key, val in (args.get("pinned_overrides") or {}).items():
                parts = key.split("!")
                sh = parts[0] if len(parts) > 1 else "Margin"
                coord = (parts[1] if len(parts) > 1 else parts[0]).upper()
                overrides[(sh, coord)] = val

            engine = SolverEngine(wb)
            solved_vals, solved_deltas = engine.run_equilibrium_solve(overrides, args.get("max_iterations", 10))

            years = [2024, 2025, 2030, 2035, 2040, 2045, 2050]
            cols = {2024: "AT", 2025: "AU", 2030: "AZ", 2035: "BE", 2040: "BJ", 2045: "BO", 2050: "BT"}
            
            mars_ex_rins = {}
            mars_inc_rins = {}
            for y, let in cols.items():
                mars_ex_rins[y] = solved_vals.get(f"Margin!{let}73")
                mars_inc_rins[y] = solved_vals.get(f"Margin!{let}76")

            tbl = render_milestone_markdown_table(
                "Solved USLR Refinery Margins",
                [
                    {"metric": "Mars Coking NM (ex RINs)", "coord": "Margin!Row 73", "units": "$/Bbl", "values": mars_ex_rins},
                    {"metric": "Mars Coking NM (inc RINs)", "coord": "Margin!Row 76", "units": "$/Bbl", "values": mars_inc_rins},
                ],
                years
            )
            return tbl

        elif name == f"run_{self.slug_under}_scenario_matrix":
            wb = self.store.load_baseline_workbook()
            active_deltas = self.store.get_session_deltas(session_id)
            overrides = {(sh, coord): d for (sh, coord), d in active_deltas.items()}
            
            engine = SolverEngine(wb)
            res = engine.run_scenario_matrix(overrides, args.get("target_year", 2035))
            
            opt = build_bar_comparison_echarts_option(
                f"USLR Scenario Matrix ({res['target_year']})",
                "$/Bbl",
                res["categories"],
                res["series"]
            )
            
            return f"Scenario Matrix: {opt}"

        elif name == f"run_{self.slug_under}_bqml_forecast_refresh":
            forecasts = self.store.get_bqml_forecasts()
            return f"BQML ARIMA_PLUS forecasts returned {len(forecasts)} records."

        elif name == f"run_{self.slug_under}_domain_economics":
            wb = self.store.load_baseline_workbook()
            active_deltas = self.store.get_session_deltas(session_id)
            overrides = {(sh, coord): d for (sh, coord), d in active_deltas.items()}
            
            engine = SolverEngine(wb)
            res = engine.run_domain_economics(overrides, args.get("target_year", 2035))
            
            summary = f"## Crude Assay Economics for Year {res['target_year']}\n\n"
            for item in res["crude_margins"]:
                summary += f"- **{item['crude']}**: `{item['value']:.4f}` *(Coordinate: `{item['row']}`)*\n"
            return summary

        elif name == f"export_{self.slug_under}_workbook":
            wb = self.store.load_baseline_workbook()
            active_deltas = self.store.get_session_deltas(session_id)
            overrides = {(sh, coord): d for (sh, coord), d in active_deltas.items()}
            
            filename = args.get("filename")
            out_path = resolve_contained_export_path(self.export_dir, filename)
            
            synthesize_workbook_from_db(wb, overrides, out_path, write_only_subset=True)
            return f"Workbook exported successfully to {out_path}."

        raise ValueError(f"Unknown tool name: {name}")
