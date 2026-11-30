"""Production 7-Tool MCP Surface & Dispatcher (matching `eulr-bq-twin` standard)."""

from __future__ import annotations

import json
import logging
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .config import settings
from .bq_store import DigitalTwinStore
from .solver_engine import SolverEngine
from .xlsx_synthesizer import synthesize_workbook, resolve_contained_export_path

logger = logging.getLogger(__name__)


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


class McpDispatcher:
    """Stateful JSON-RPC dispatcher wrapping BigQuery Store, Solver, and Synthesizer."""

    def __init__(self, store: DigitalTwinStore, solver: SolverEngine) -> None:
        self.store = store
        self.solver = solver
        self.slug_under = "felr"
        self.model_label = "FELR Circular Equilibrium Model"
        self.dataset_fqn = f"{store.project_id}.{store.dataset_id}"
        self.tools = build_standard_7_tools(self.slug_under, self.model_label, self.dataset_fqn)

    def handle_jsonrpc(self, body: dict[str, Any], session_id: str = "default") -> dict[str, Any] | None:
        """Process standard JSON-RPC request and dispatch to corresponding tool."""
        req_id = body.get("id")
        method = body.get("method")
        
        # Standard MCP tools/list
        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"tools": self.tools}
            }

        # Handle tools/call
        tool_name = ""
        args = {}
        if method == "tools/call":
            params = body.get("params", {})
            tool_name = params.get("name", "")
            args = params.get("arguments", {})
        else:
            # Fallback to direct method invocation if called as custom RPC
            tool_name = method or ""
            args = body.get("params", {})

        if not tool_name:
            return self._err_resp(req_id, -32600, "Invalid Request")

        # Resolve session_id
        session_id = args.get("session_id") or session_id or "default"

        try:
            result_data = self._dispatch_tool(tool_name, args, session_id)
            if result_data is None:
                return self._err_resp(req_id, -32601, f"Method not found: {tool_name}")

            # Return in standard MCP tools/call response envelope
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(result_data, indent=2)
                        }
                    ]
                }
            }
        except Exception as exc:
            logger.exception(f"Error executing tool {tool_name}")
            return self._err_resp(req_id, -32603, f"Internal error: {exc}")

    def _dispatch_tool(self, name: str, args: dict[str, Any], session_id: str) -> dict[str, Any] | None:
        if name == f"get_{self.slug_under}_session_assumptions":
            return self._get_session_assumptions(session_id)
        elif name == f"update_{self.slug_under}_session_overrides":
            return self._update_session_overrides(session_id, args)
        elif name == f"run_{self.slug_under}_equilibrium_solve":
            return self._run_equilibrium_solve(session_id, args)
        elif name == f"run_{self.slug_under}_scenario_matrix":
            return self._run_scenario_matrix(session_id, args)
        elif name == f"run_{self.slug_under}_bqml_forecast_refresh":
            return self._run_bqml_forecast_refresh(session_id, args)
        elif name == f"run_{self.slug_under}_domain_economics":
            return self._run_domain_economics(session_id, args)
        elif name == f"export_{self.slug_under}_workbook":
            return self._export_workbook(session_id, args)
        return None

    def _get_session_assumptions(self, session_id: str) -> dict[str, Any]:
        deltas = self.store.get_session_deltas(session_id)
        # We also run clean solve to output baseline milestone tables
        clean_solve = self.solver.run_equilibrium_solve(session_id, store=self.store)
        
        return {
            "session_id": session_id,
            "active_overrides_count": len(deltas),
            "active_overrides": {f"{k[0]}!{k[1]}": v for k, v in deltas.items()},
            "years": clean_solve["years"],
            "series_rows": clean_solve["series_rows"],
            "artifact_markdown": clean_solve["artifact_markdown"]
        }

    def _update_session_overrides(self, session_id: str, args: dict[str, Any]) -> dict[str, Any]:
        reset_to_baseline = args.get("reset_to_baseline", False)
        why_context = args.get("why_context") or "Analyst session configuration"
        
        if reset_to_baseline:
            # Stage tombstone rows for all active overrides
            active = self.store.get_session_deltas(session_id)
            tombstones = []
            for (sh, coord) in active.keys():
                # Get row and col numbers
                # Coordinate might be like 'AT88'. Let's parse
                r_num = 1
                c_num = 1
                # Try search row index
                m = re.match(r"^([A-Za-z]+)(\d+)$", coord)
                if m:
                    r_num = int(m.group(2))
                    c_num = col_letter_to_index(m.group(1))

                tombstones.append({
                    "sheet_name": sh,
                    "cell_coord": coord,
                    "row_num": r_num,
                    "col_num": c_num,
                    "delta_kind": "RESET_TOMBSTONE",
                    "numeric_value": None,
                    "string_value": None
                })
            
            self.store.record_deltas_and_audit(
                session_id=session_id,
                deltas=tombstones,
                who_principal="analyst_agent",
                source_tool="update_felr_session_overrides",
                why_context=why_context
            )
            return {"passed": True, "reset_completed": True, "staged_count": len(tombstones)}

        # Parse driver_overrides and pinned_overrides
        driver_overrides = args.get("driver_overrides") or {}
        pinned_overrides = args.get("pinned_overrides") or {}
        
        deltas = []
        for k, v in {**driver_overrides, **pinned_overrides}.items():
            # Parse sheet and coordinate
            sh = "Crude"
            coord = k
            if "!" in k:
                parts = k.split("!")
                sh = parts[0].strip("'")
                coord = parts[1]
            coord = coord.upper()

            r_num = 1
            c_num = 1
            m = re.match(r"^([A-Za-z]+)(\d+)$", coord)
            if m:
                r_num = int(m.group(2))
                c_num = col_letter_to_index(m.group(1))

            delta_kind = "USER_OVERRIDE"
            num_val = None
            str_val = None
            if isinstance(v, (int, float)):
                num_val = float(v)
            else:
                str_val = str(v)

            deltas.append({
                "sheet_name": sh,
                "cell_coord": coord,
                "row_num": r_num,
                "col_num": c_num,
                "delta_kind": delta_kind,
                "numeric_value": num_val,
                "string_value": str_val
            })

        self.store.record_deltas_and_audit(
            session_id=session_id,
            deltas=deltas,
            who_principal="analyst_agent",
            source_tool="update_felr_session_overrides",
            why_context=why_context
        )

        return {
            "passed": True,
            "staged_count": len(deltas),
            "why_context": why_context
        }

    def _run_equilibrium_solve(self, session_id: str, args: dict[str, Any]) -> dict[str, Any]:
        max_iter = args.get("max_iterations", 15)
        driver_overrides = args.get("driver_overrides") or {}
        pinned_overrides = args.get("pinned_overrides") or {}
        
        return self.solver.run_equilibrium_solve(
            session_id=session_id,
            max_iterations=max_iter,
            driver_overrides=driver_overrides,
            pinned_overrides=pinned_overrides,
            store=self.store
        )

    def _run_scenario_matrix(self, session_id: str, args: dict[str, Any]) -> dict[str, Any]:
        target_year = args.get("target_year") or 2035
        return self.solver.run_scenario_matrix(session_id=session_id, target_year=target_year, store=self.store)

    def _run_bqml_forecast_refresh(self, session_id: str, args: dict[str, Any]) -> dict[str, Any]:
        apply_to_session = args.get("apply_to_session", True)
        return self.solver.run_bqml_forecast_refresh(session_id=session_id, apply_to_session=apply_to_session, store=self.store)

    def _run_domain_economics(self, session_id: str, args: dict[str, Any]) -> dict[str, Any]:
        target_year = args.get("target_year") or 2035
        return self.solver.run_domain_economics(session_id=session_id, target_year=target_year, store=self.store)

    def _export_workbook(self, session_id: str, args: dict[str, Any]) -> dict[str, Any]:
        filename = args.get("filename") or f"FELR_ScenarioExport_{session_id}.xlsx"
        
        # Save synthesizer file to settings.export_dir
        export_path = synthesize_workbook(
            session_id=session_id,
            output_filename=filename,
            export_dir=settings.export_dir,
            store=self.store,
            seed_workbook_path=self.solver.workbook_path
        )
        
        return {
            "passed": True,
            "filename": export_path.name,
            "local_path": str(export_path),
            "download_url": f"/v1/exports/{export_path.name}"
        }

    def _err_resp(self, req_id: Any, code: int, msg: str) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": code, "message": msg}
        }
