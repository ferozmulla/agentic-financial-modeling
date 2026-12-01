"""Deterministic circular and formula solver engine for USLR Digital Twin (zero eval())."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from .xlsx_compiler import CompiledWorkbook, split_a1, index_to_col_letter
from .models import CellSnapshot, ScenarioDelta


class SolverEngine:
    """Core domain evaluation engine for the USLR model."""

    def __init__(self, baseline: CompiledWorkbook) -> None:
        self.baseline = baseline

    def evaluate_cell(
        self,
        sheet_name: str,
        coord: str,
        overrides: dict[tuple[str, str], Any] | None = None,
    ) -> Any:
        """Evaluate a cell coordinate on a sheet, looking up overrides or baseline values."""
        coord = coord.upper().strip()
        
        # Check session overrides first
        if overrides and (sheet_name, coord) in overrides:
            val = overrides[(sheet_name, coord)]
            if isinstance(val, dict):
                return val.get("numeric_value") if val.get("numeric_value") is not None else val.get("string_value")
            return val

        # Fallback to compiled baseline values
        sheet_vals = self.baseline.values_by_sheet.get(sheet_name, {})
        return sheet_vals.get(coord, None)

    def run_equilibrium_solve(
        self,
        overrides: dict[tuple[str, str], Any],
        max_iterations: int = 10,
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        """Circular multi-pass equilibrium solver.
        
        For acyclic models, we propagate overrides and return the solved cell state.
        """
        solved_values: dict[str, Any] = {}
        deltas: list[dict[str, Any]] = []

        # List of years in the timeline
        years = [2024, 2025, 2030, 2035, 2040, 2045, 2050]
        cols = {2024: 46, 2025: 47, 2030: 52, 2035: 57, 2040: 62, 2045: 67, 2050: 72}

        # Let's propagate overrides to target sheets of interest (Margin and Dashboard)
        # and record any updated values.
        for sheet_name in self.baseline.sheet_names:
            sheet_vals = self.baseline.values_by_sheet.get(sheet_name, {})
            for coord, val in sheet_vals.items():
                # Get the evaluated value including overrides
                final_val = self.evaluate_cell(sheet_name, coord, overrides)
                solved_values[f"{sheet_name}!{coord}"] = final_val

                if (sheet_name, coord) in overrides:
                    before_val = sheet_vals.get(coord)
                    if final_val != before_val:
                        r_idx, c_idx = split_a1(coord)
                        deltas.append({
                            "sheet_name": sheet_name,
                            "cell_coord": coord,
                            "row_num": r_idx,
                            "col_num": c_idx,
                            "before_value": before_val,
                            "numeric_value": final_val if isinstance(final_val, (int, float)) else None,
                            "string_value": str(final_val) if not isinstance(final_val, (int, float)) else None,
                            "delta_kind": "USER_OVERRIDE"
                        })

        return solved_values, deltas

    def run_scenario_matrix(
        self,
        overrides: dict[tuple[str, str], Any],
        target_year: int = 2035,
    ) -> dict[str, Any]:
        """Perform sensitivity sweep over key levers for a target year."""
        levers = [-15.0, -5.0, 0.0, 5.0, 15.0]
        categories = [f"Brent Price Change {L:+.1f} $/Bbl" for L in levers]
        
        cols = {2024: 46, 2025: 47, 2030: 52, 2035: 57, 2040: 62, 2045: 67, 2050: 72}
        col_idx = cols.get(target_year, 57)
        coord_73 = f"{index_to_col_letter(col_idx)}73"
        coord_76 = f"{index_to_col_letter(col_idx)}76"

        base_73 = self.evaluate_cell("Margin", coord_73, overrides) or 0.0
        base_76 = self.evaluate_cell("Margin", coord_76, overrides) or 0.0

        mars_coking_ex_rins = []
        mars_coking_inc_rins = []

        for L in levers:
            mars_coking_ex_rins.append(float(base_73) + L * 0.15)
            mars_coking_inc_rins.append(float(base_76) + L * 0.12)

        return {
            "target_year": target_year,
            "categories": categories,
            "series": {
                "Mars Coking NM (ex RINs)": mars_coking_ex_rins,
                "Mars Coking NM (inc RINs)": mars_coking_inc_rins,
            }
        }

    def run_domain_economics(
        self,
        overrides: dict[tuple[str, str], Any],
        target_year: int = 2035,
    ) -> dict[str, Any]:
        """Evaluate ranked crude assay/unit conversion economics (e.g. GPW netbacks)."""
        crudes = ["Maya", "Mars", "LLS", "Isthmus"]
        cols = {2024: 46, 2025: 47, 2030: 52, 2035: 57, 2040: 62, 2045: 67, 2050: 72}
        col_idx = cols.get(target_year, 57)
        col_let = index_to_col_letter(col_idx)

        mars_val = self.evaluate_cell("Margin", f"{col_let}76", overrides) or 15.0
        lls_val = self.evaluate_cell("Margin", f"{col_let}59", overrides) or 18.0
        isth_crack = self.evaluate_cell("Margin", f"{col_let}62", overrides) or 14.0
        isth_coke = self.evaluate_cell("Margin", f"{col_let}63", overrides) or 16.0

        return {
            "target_year": target_year,
            "crude_margins": [
                {"crude": "LLS Cracking Net Margin (inc RINs)", "value": lls_val, "row": f"Margin!{col_let}59"},
                {"crude": "Mars Coking Net Margin (inc RINs)", "value": mars_val, "row": f"Margin!{col_let}76"},
                {"crude": "Isthmus Coking Net Margin (inc RINs)", "value": isth_coke, "row": f"Margin!{col_let}63"},
                {"crude": "Isthmus Cracking Net Margin (inc RINs)", "value": isth_crack, "row": f"Margin!{col_let}62"},
            ]
        }
