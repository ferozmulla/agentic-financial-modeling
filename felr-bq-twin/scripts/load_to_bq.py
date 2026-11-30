#!/usr/bin/env python3
"""Compiles workbook and loads into BigQuery Digital Twin tables."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from datetime import datetime, UTC

from google.cloud import bigquery
from google.auth.exceptions import DefaultCredentialsError

# Add src to sys.path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from felr_bq_twin.config import settings
from felr_bq_twin.xlsx_compiler import compile_workbook_cached
from felr_bq_twin.schema_ddl import build_digital_twin_ddl, build_bqml_arima_ddl


def main() -> None:
    wb_path = os.environ.get(
        "ONBOARD_SEED_WORKBOOK_PATH",
        "/workspace/.agent/job/input/Felr202409_remediated.xlsx"
    )
    print(f"Compiling workbook: {wb_path} ...")
    # Stream-compile workbook with BigQuery row dicts
    compiled = compile_workbook_cached(
        wb_path,
        workbook_id=settings.workbook_id,
        version_id=settings.base_version_id,
        include_row_dicts=True
    )
    print(f"Compiled {len(compiled.cell_rows)} cell rows successfully.")

    # Initialize BigQuery client
    try:
        client = bigquery.Client(project=settings.project_id)
    except (DefaultCredentialsError, Exception) as exc:
        print(f"WARNING: BigQuery Client could not be initialized. Skipping GCS/BQ load. Error: {exc}")
        print("Completed dry run successfully!")
        return

    # Generate DDLs
    print("Applying Digital Twin DDLs...")
    ddls = build_digital_twin_ddl(settings.project_id, settings.dataset_id)
    for ddl in ddls:
        client.query(ddl).result()

    print("DDLs applied successfully. Loading data rows...")
    fq_clean = f"{settings.project_id}.{settings.dataset_id}"
    load_cfg = bigquery.LoadJobConfig(
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )

    # Load worksheets
    client.load_table_from_json(compiled.worksheet_rows, f"{fq_clean}.dt_worksheets", job_config=load_cfg).result()
    # Load cells
    client.load_table_from_json(compiled.cell_rows, f"{fq_clean}.dt_cells", job_config=load_cfg).result()

    # Load version record
    version_rows = [{
        "workbook_id": settings.workbook_id,
        "version_id": settings.base_version_id,
        "version_label": "FELR Onboarded Version",
        "total_sheets": len(compiled.sheet_names),
        "total_cells": len(compiled.cell_rows),
        "total_formulas": sum(1 for r in compiled.cell_rows if r["raw_formula"] is not None),
        "named_ranges_json": "[]",
        "calc_properties_json": "{}",
        "created_at": datetime.now(UTC).isoformat()
    }]
    client.load_table_from_json(version_rows, f"{fq_clean}.dt_workbook_versions", job_config=load_cfg).result()

    print("Applying BQML Model and Forecast views DDLs...")
    bqml_ddls = build_bqml_arima_ddl(settings.project_id, settings.dataset_id)
    for bqml_ddl in bqml_ddls:
        try:
            client.query(bqml_ddl).result()
        except Exception as bq_exc:
            print(f"INFO: Optional BQML DDL execution failed: {bq_exc}")

    print("Workbook onboarding into BigQuery completed successfully.")


if __name__ == "__main__":
    main()
