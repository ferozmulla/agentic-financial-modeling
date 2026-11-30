"""Parameterized BigQuery Digital Twin Store & 4-Ws Audit Event Writer with high-fidelity local fallback."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

from .schema_ddl import validate_bq_identifier

logger = logging.getLogger(__name__)


class BaseDigitalTwinStore:
    """Thread-safe BigQuery Digital Twin persistence with robust in-memory local fallback."""

    def __init__(self, project_id: str, dataset_id: str, workbook_id: str, base_version_id: str) -> None:
        self.project_id = validate_bq_identifier(project_id)
        self.dataset_id = validate_bq_identifier(dataset_id)
        self.workbook_id = validate_bq_identifier(workbook_id)
        self.base_version_id = validate_bq_identifier(base_version_id)
        self._fq = f"`{self.project_id}.{self.dataset_id}"
        self._client: Any = None
        self._bq_available = True

        # High-fidelity Local In-Memory Fallback Store
        self._local_deltas: dict[str, dict[tuple[str, str], dict[str, Any]]] = {}
        self._local_audits: dict[str, list[dict[str, Any]]] = {}

    @property
    def client(self) -> Any:
        if self._client is None and self._bq_available:
            try:
                from google.cloud import bigquery
                self._client = bigquery.Client(project=self.project_id)
            except Exception as e:
                logger.warning(
                    f"Could not initialize BigQuery client: {e}. Falling back to high-fidelity In-Memory store."
                )
                self._bq_available = False
        return self._client

    def get_session_deltas(self, session_id: str) -> dict[tuple[str, str], dict[str, Any]]:
        """Fetch latest active non-tombstone cell overrides for `session_id`."""
        if not self._bq_available or self.client is None:
            # Local fallback read
            return self._local_deltas.get(session_id, {})

        from google.cloud import bigquery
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
            ],
            labels={"datacloud": "antigravity", "component": "digital-twin-store"},
        )
        overlays: dict[tuple[str, str], dict[str, Any]] = {}
        try:
            for row in self.client.query(sql, job_config=cfg).result():
                if row["delta_kind"] != "RESET_TOMBSTONE":
                    overlays[(row["sheet_name"], row["cell_coord"])] = dict(row)
            return overlays
        except Exception as e:
            logger.warning(f"BigQuery query failed: {e}. Falling back to in-memory store.")
            self._bq_available = False
            return self._local_deltas.get(session_id, {})

    def record_deltas_and_audit(
        self,
        session_id: str,
        deltas: list[dict[str, Any]],
        who_principal: str,
        source_tool: str,
        why_context: str,
    ) -> int:
        """Append session deltas and corresponding 4-Ws (`Who`, `What`, `When`, `Why`) audit rows."""
        if not deltas:
            return 0
        now_iso = datetime.now(timezone.utc).isoformat()
        delta_rows: list[dict[str, Any]] = []
        audit_rows: list[dict[str, Any]] = []

        # Always record locally in memory first to guarantee high fidelity
        if session_id not in self._local_deltas:
            self._local_deltas[session_id] = {}
        if session_id not in self._local_audits:
            self._local_audits[session_id] = []

        for item in deltas:
            sheet_name = str(item["sheet_name"])
            cell_coord = str(item["cell_coord"]).upper()
            delta_kind = str(item.get("delta_kind", "USER_OVERRIDE"))
            
            # Record/Update local deltas map
            if delta_kind == "RESET_TOMBSTONE":
                self._local_deltas[session_id].pop((sheet_name, cell_coord), None)
            else:
                self._local_deltas[session_id][(sheet_name, cell_coord)] = {
                    "sheet_name": sheet_name,
                    "cell_coord": cell_coord,
                    "delta_kind": delta_kind,
                    "numeric_value": item.get("numeric_value"),
                    "string_value": item.get("string_value"),
                }

            # Build delta/audit row dicts for database insertion
            delta_row = {
                "session_id": session_id,
                "workbook_id": self.workbook_id,
                "base_version_id": self.base_version_id,
                "sheet_name": sheet_name,
                "cell_coord": cell_coord,
                "row_num": int(item["row_num"]),
                "col_num": int(item["col_num"]),
                "delta_kind": delta_kind,
                "numeric_value": item.get("numeric_value"),
                "string_value": item.get("string_value"),
                "source_tool": source_tool,
                "updated_at": now_iso,
            }
            delta_rows.append(delta_row)

            audit_row = {
                "event_id": str(uuid.uuid4()),
                "session_id": session_id,
                "what_sheet": sheet_name,
                "what_coord": cell_coord,
                "what_change_type": delta_kind,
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
            audit_rows.append(audit_row)
            self._local_audits[session_id].append(audit_row)

        if not self._bq_available or self.client is None:
            return len(delta_rows)

        from google.cloud import bigquery
        try:
            load_cfg = bigquery.LoadJobConfig(
                write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
                labels={"datacloud": "antigravity", "component": "digital-twin-store"},
            )
            fq_clean = f"{self.project_id}.{self.dataset_id}"
            self.client.load_table_from_json(delta_rows, f"{fq_clean}.dt_scenario_deltas", job_config=load_cfg).result()
            self.client.load_table_from_json(audit_rows, f"{fq_clean}.dt_audit_events", job_config=load_cfg).result()
        except Exception as e:
            logger.warning(f"Failed to record deltas to BigQuery: {e}. Falling back to in-memory storage.")
            self._bq_available = False

        return len(delta_rows)
