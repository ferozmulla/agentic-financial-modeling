"""7-Tool Production MCP Surface Schema Builder."""

from __future__ import annotations

from typing import Any


def build_standard_7_tools(slug_under: str, model_label: str, dataset_fqn: str) -> list[dict[str, Any]]:
    """Generate the standard 7-tool JSON-RPC MCP schema list for `<slug_under>`."""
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
                "additionalProperties": True,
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
                "additionalProperties": True,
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
                "additionalProperties": True,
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
                "additionalProperties": True,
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
                "additionalProperties": True,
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
                "additionalProperties": True,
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
                "additionalProperties": True,
            },
        },
    ]
