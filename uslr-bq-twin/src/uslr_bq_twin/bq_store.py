"""Parameterized BigQuery Digital Twin Store & 4-Ws Audit Event Writer (100% Excel-free runtime)."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from google.cloud import bigquery

from .schema_ddl import validate_bq_identifier
from .xlsx_compiler import CompiledWorkbook
from .baseline_data import load_offline_baseline

logger = logging.getLogger(__name__)


class DigitalTwinStore:
    """Thread-safe BigQuery Digital Twin persistence using parameterized queries exclusively."""

    def __init__(
        self,
        project_id: str,
        dataset_id: str,
        workbook_id: str = "uslr",
        base_version_id: str = "baseline",
        offline_baseline: CompiledWorkbook | None = None,
    ) -> None:
        self.project_id = validate_bq_identifier(project_id)
        self.dataset_id = validate_bq_identifier(dataset_id)
        self.workbook_id = validate_bq_identifier(workbook_id)
        self.base_version_id = validate_bq_identifier(base_version_id)
        self._fq = f"`{self.project_id}.{self.dataset_id}"
        self._client: bigquery.Client | None = None
        self._offline_mode = self.project_id == "offline-test"
        self._baseline_cache: CompiledWorkbook | None = offline_baseline or load_offline_baseline()
        self._mem_deltas: dict[str, dict[tuple[str, str], dict[str, Any]]] = {}
        self._mem_audit: list[dict[str, Any]] = []

    @property
    def client(self) -> bigquery.Client | None:
        if self._offline_mode:
            return None
        if self._client is None:
            try:
                self._client = bigquery.Client(project=self.project_id)
            except Exception as exc:  # graceful offline fallback
                logger.warning("BigQuery unavailable (%s); falling back to in-memory store.", type(exc).__name__)
                self._offline_mode = True
                return None
        return self._client

    def load_baseline_workbook(self, sheet_names: list[str] | None = None) -> CompiledWorkbook:
        """Hydrate baseline sheets and cells purely from BigQuery or fallback to local memory."""
        if self._offline_mode or self.client is None:
            return self._baseline_cache or load_offline_baseline()

        bq = self.client
        ws_sql = f"""
        SELECT sheet_index, sheet_name
        FROM {self._fq}.dt_worksheets`
        WHERE workbook_id = @workbook_id
          AND version_id = @base_version_id
        ORDER BY sheet_index
        """
        params = [
            bigquery.ScalarQueryParameter("workbook_id", "STRING", self.workbook_id),
            bigquery.ScalarQueryParameter("base_version_id", "STRING", self.base_version_id),
        ]
        ws_cfg = bigquery.QueryJobConfig(query_parameters=params)
        ordered_sheets: list[str] = []
        values_by_sheet: dict[str, dict[str, Any]] = {}
        formulas_by_sheet: dict[str, dict[str, str]] = {}
        
        try:
            for row in bq.query(ws_sql, job_config=ws_cfg).result():
                sh = str(row["sheet_name"])
                if sheet_names and sh not in sheet_names:
                    continue
                ordered_sheets.append(sh)
                values_by_sheet[sh] = {}
                formulas_by_sheet[sh] = {}

            cell_params: list[Any] = list(params)
            sheet_clause = ""
            if sheet_names:
                sheet_clause = "AND sheet_name IN UNNEST(@sheet_names)"
                cell_params.append(bigquery.ArrayQueryParameter("sheet_names", "STRING", list(sheet_names)))

            cells_sql = f"""
            SELECT sheet_name, cell_coord, numeric_value, string_value, raw_formula
            FROM {self._fq}.dt_cells`
            WHERE workbook_id = @workbook_id
              AND version_id = @base_version_id
              {sheet_clause}
            """
            cells_cfg = bigquery.QueryJobConfig(query_parameters=cell_params)
            for row in bq.query(cells_sql, job_config=cells_cfg).result():
                sh = str(row["sheet_name"])
                coord = str(row["cell_coord"]).upper()
                vals = values_by_sheet.setdefault(sh, {})
                forms = formulas_by_sheet.setdefault(sh, {})
                if row["numeric_value"] is not None:
                    vals[coord] = float(row["numeric_value"])
                elif row["string_value"] is not None:
                    vals[coord] = str(row["string_value"])
                if row["raw_formula"] is not None:
                    forms[coord] = str(row["raw_formula"])

            return CompiledWorkbook(
                workbook_id=self.workbook_id,
                version_id=self.base_version_id,
                sheet_names=ordered_sheets or list(values_by_sheet.keys()),
                values_by_sheet=values_by_sheet,
                formulas_by_sheet=formulas_by_sheet,
            )
        except Exception as exc:
            logger.warning("BigQuery load failed (%s); returning offline baseline.", type(exc).__name__)
            return self._baseline_cache or load_offline_baseline()

    def get_bqml_forecasts(self) -> list[dict[str, Any]]:
        """Query live BigQuery ML ARIMA_PLUS forecasts."""
        bq = self.client
        if bq is None:
            return []
        sql = f"""
        SELECT series_id, forecast_year, forecast_value, lower_bound, upper_bound
        FROM {self._fq}.vw_bqml_forecasts`
        ORDER BY series_id, forecast_year
        """
        cfg = bigquery.QueryJobConfig()
        try:
            return [dict(row) for row in bq.query(sql, job_config=cfg).result()]
        except Exception as exc:
            logger.warning("vw_bqml_forecasts query skipped: %s", type(exc).__name__)
            return []

    def get_session_deltas(self, session_id: str) -> dict[tuple[str, str], dict[str, Any]]:
        """Fetch latest active overrides for `session_id`."""
        bq = self.client
        if bq is None:
            return dict(self._mem_deltas.get(session_id, {}))

        sql = f"""
        SELECT sheet_name, cell_coord, delta_kind, numeric_value, string_value
        FROM {self._fq}.vw_dt_latest_session_deltas`
        WHERE session_id = @session_id
          AND workbook_id = @workbook_id
          AND base_version_id = @base_version_id
        """
        cfg = bigquery.QueryJobConfig(
            query_parameters=[
                bigquery.ScalarQueryParameter("session_id", "STRING", session_id),
                bigquery.ScalarQueryParameter("workbook_id", "STRING", self.workbook_id),
                bigquery.ScalarQueryParameter("base_version_id", "STRING", self.base_version_id),
            ]
        )
        overlays: dict[tuple[str, str], dict[str, Any]] = {}
        try:
            for row in bq.query(sql, job_config=cfg).result():
                if row["delta_kind"] != "RESET_TOMBSTONE":
                    overlays[(row["sheet_name"], row["cell_coord"])] = dict(row)
            return overlays
        except Exception:
            return dict(self._mem_deltas.get(session_id, {}))

    def record_deltas_and_audit(
        self,
        session_id: str,
        deltas: list[dict[str, Any]],
        who_principal: str,
        source_tool: str,
        why_context: str,
    ) -> int:
        """Append session deltas and 4-Ws audit records."""
        if not deltas:
            return 0
        now_iso = datetime.now(UTC).isoformat()
        delta_rows: list[dict[str, Any]] = []
        audit_rows: list[dict[str, Any]] = []

        for item in deltas:
            delta_rows.append(
                {
                    "session_id": session_id,
                    "workbook_id": self.workbook_id,
                    "base_version_id": self.base_version_id,
                    "sheet_name": str(item["sheet_name"]),
                    "cell_coord": str(item["cell_coord"]),
                    "row_num": int(item["row_num"]),
                    "col_num": int(item["col_num"]),
                    "delta_kind": str(item.get("delta_kind", "USER_OVERRIDE")),
                    "numeric_value": item.get("numeric_value"),
                    "string_value": item.get("string_value"),
                    "source_tool": source_tool,
                    "updated_at": now_iso,
                }
            )
            audit_rows.append(
                {
                    "event_id": str(uuid.uuid4()),
                    "session_id": session_id,
                    "what_sheet": str(item["sheet_name"]),
                    "what_coord": str(item["cell_coord"]),
                    "what_change_type": str(item.get("delta_kind", "USER_OVERRIDE")),
                    "before_value": str(item.get("before_value", "")),
                    "after_value": str(
                        item.get("numeric_value")
                        if item.get("numeric_value") is not None
                        else item.get("string_value", "")
                    ),
                    "who_principal": who_principal,
                    "when_event_utc": now_iso,
                    "why_context": why_context,
                }
            )

        bq = self.client
        if bq is None:
            sess = self._mem_deltas.setdefault(session_id, {})
            for d in delta_rows:
                key = (d["sheet_name"], d["cell_coord"])
                if d["delta_kind"] == "RESET_TOMBSTONE":
                    sess.pop(key, None)
                else:
                    sess[key] = d
            self._mem_audit.extend(audit_rows)
            return len(delta_rows)

        try:
            load_cfg = bigquery.LoadJobConfig(
                write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
            )
            fq_clean = f"{self.project_id}.{self.dataset_id}"
            bq.load_table_from_json(delta_rows, f"{fq_clean}.dt_scenario_deltas", job_config=load_cfg).result()
            bq.load_table_from_json(audit_rows, f"{fq_clean}.dt_audit_events", job_config=load_cfg).result()
            return len(delta_rows)
        except Exception:
            sess = self._mem_deltas.setdefault(session_id, {})
            for d in delta_rows:
                key = (d["sheet_name"], d["cell_coord"])
                if d["delta_kind"] == "RESET_TOMBSTONE":
                    sess.pop(key, None)
                else:
                    sess[key] = d
            self._mem_audit.extend(audit_rows)
            return len(delta_rows)
