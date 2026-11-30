#!/usr/bin/env python3
"""Database loading executable for the USLR Digital Twin.

Compiles the seed workbook, chunks cell snapshots, loads tables to BigQuery,
and provisions BQML forecasting.
"""

from __future__ import annotations

import logging
import os
import sys
from datetime import datetime, UTC
from pathlib import Path
from google.cloud import bigquery

from uslr_bq_twin.config import settings
from uslr_bq_twin.xlsx_compiler import compile_workbook_cached, index_to_col_letter
from uslr_bq_twin.schema_ddl import build_digital_twin_ddl, build_bqml_arima_ddl

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("load_to_bq")


def chunk_list(lst: list, size: int):
    """Yield successive n-sized chunks from lst."""
    for i in range(0, len(lst), size):
        yield lst[i : i + size]


def load_to_bigquery():
    """Execute the full data loading flow."""
    xlsx_path_str = os.getenv(
        "ONBOARD_SEED_WORKBOOK_PATH",
        "/workspace/.agent/job/input/Uslr202409_remediated.xlsx"
    )
    xlsx_path = Path(xlsx_path_str)
    if not xlsx_path.exists():
        logger.error("Seed workbook not found at %s. Exiting.", xlsx_path)
        sys.exit(1)

    logger.info("Compiling seed workbook: %s", xlsx_path)
    try:
        compiled = compile_workbook_cached(
            str(xlsx_path),
            workbook_id=settings.workbook_id,
            version_id=settings.base_version_id,
            include_row_dicts=True
        )
    except Exception as exc:
        logger.error("Failed to compile workbook: %s", exc)
        sys.exit(1)

    logger.info(
        "Compiled successfully. Found %d sheets, %d total cells.",
        len(compiled.sheet_names),
        len(compiled.cell_rows)
    )

    project_id = settings.project_id
    dataset_id = settings.dataset_id

    # Check for offline test flag
    if project_id == "offline-test" or not os.getenv("GOOGLE_APPLICATION_CREDENTIALS") and not os.getenv("GOOGLE_CLOUD_PROJECT"):
        logger.warning("Running in OFFLINE mode. Skipping live BigQuery load.")
        return

    logger.info("Initializing BigQuery client for project: %s", project_id)
    try:
        bq_client = bigquery.Client(project=project_id)
    except Exception as exc:
        logger.warning("Could not initialize BigQuery client: %s. Proceeding offline.", exc)
        return

    # 1. Provision schemas and tables
    logger.info("Provisioning BigQuery tables & schemas...")
    ddl_statements = build_digital_twin_ddl(project_id, dataset_id)
    for ddl in ddl_statements:
        try:
            logger.info("Executing DDL:\n%s", ddl.strip())
            bq_client.query(ddl).result()
        except Exception as exc:
            logger.error("DDL execution failed: %s", exc)
            sys.exit(1)

    # 2. Prepare Version Metadata
    logger.info("Loading version metadata...")
    version_row = {
        "workbook_id": settings.workbook_id,
        "version_id": settings.base_version_id,
        "version_label": "USLR Refinery Onboarding Baseline",
        "total_sheets": len(compiled.sheet_names),
        "total_cells": len(compiled.cell_rows),
        "total_formulas": sum(1 for c in compiled.cell_rows if c.get("raw_formula") is not None),
        "named_ranges_json": "{}",
        "calc_properties_json": "{}",
        "created_at": datetime.now(UTC).isoformat(),
    }
    try:
        load_cfg = bigquery.LoadJobConfig(write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE)
        bq_client.load_table_from_json(
            [version_row],
            f"{project_id}.{dataset_id}.dt_workbook_versions",
            job_config=load_cfg
        ).result()
    except Exception as exc:
        logger.error("Failed to load workbook versions: %s", exc)
        sys.exit(1)

    # 3. Load Worksheet Metadata
    logger.info("Loading worksheet metadata...")
    try:
        load_cfg = bigquery.LoadJobConfig(write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE)
        bq_client.load_table_from_json(
            compiled.worksheet_rows,
            f"{project_id}.{dataset_id}.dt_worksheets",
            job_config=load_cfg
        ).result()
    except Exception as exc:
        logger.error("Failed to load worksheets: %s", exc)
        sys.exit(1)

    # 4. Chunk-load Cell Snapshots (chunk size = 25,000)
    logger.info("Loading cell snapshots in chunks of 25,000...")
    chunks = list(chunk_list(compiled.cell_rows, 25000))
    for idx, chunk in enumerate(chunks):
        logger.info("Uploading chunk %d/%d (%d cells)...", idx + 1, len(chunks), len(chunk))
        # Initial write is WRITE_TRUNCATE, subsequent ones are WRITE_APPEND
        write_disp = (
            bigquery.WriteDisposition.WRITE_TRUNCATE
            if idx == 0
            else bigquery.WriteDisposition.WRITE_APPEND
        )
        try:
            load_cfg = bigquery.LoadJobConfig(write_disposition=write_disp)
            bq_client.load_table_from_json(
                chunk,
                f"{project_id}.{dataset_id}.dt_cells",
                job_config=load_cfg
            ).result()
        except Exception as exc:
            logger.error("Failed loading cell chunk %d: %s", idx, exc)
            sys.exit(1)

    # 5. Extract and load driver trajectories
    logger.info("Extracting and loading driver trajectories...")
    trajectories = []
    # KeyInputs Row 40 is ULS Diesel; Row 46 is 3% HSFO
    # Years: 2024 (AT), 2025 (AU), 2030 (AZ), 2035 (BE), 2040 (BJ), 2045 (BO), 2050 (BT)
    years_cols = {
        2024: "AT", 2025: "AU", 2030: "AZ", 2035: "BE", 2040: "BJ", 2045: "BO", 2050: "BT"
    }
    ki_vals = compiled.values_by_sheet.get("KeyInputs", {})

    for yr, col_let in years_cols.items():
        # ULS Diesel
        val_diesel = ki_vals.get(f"{col_let}40")
        if val_diesel is not None:
            trajectories.append({
                "domain_group": "Products",
                "series_id": "uls_diesel",
                "series_label": "ULS Diesel",
                "units": "cpg",
                "target_sheet": "KeyInputs",
                "target_row": 40,
                "forecast_year": yr,
                "series_date": f"{yr}-01-01",
                "actual_value": float(val_diesel),
            })

        # 3% HSFO
        val_hsfo = ki_vals.get(f"{col_let}46")
        if val_hsfo is not None:
            trajectories.append({
                "domain_group": "Crudes",
                "series_id": "hsfo_3pct",
                "series_label": "3% HSFO",
                "units": "$/Bbl",
                "target_sheet": "KeyInputs",
                "target_row": 46,
                "forecast_year": yr,
                "series_date": f"{yr}-01-01",
                "actual_value": float(val_hsfo),
            })

    if trajectories:
        logger.info("Loading %d driver trajectory points...", len(trajectories))
        try:
            load_cfg = bigquery.LoadJobConfig(write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE)
            bq_client.load_table_from_json(
                trajectories,
                f"{project_id}.{dataset_id}.dt_driver_trajectories",
                job_config=load_cfg
            ).result()
        except Exception as exc:
            logger.error("Failed to load driver trajectories: %s", exc)
            sys.exit(1)

    # 6. Optional ARIMA ML models and forecast views
    logger.info("Setting up BigQuery ML ARIMA_PLUS models and forecast views...")
    arima_ddls = build_bqml_arima_ddl(project_id, dataset_id, horizon=25)
    for ddl in arima_ddls:
        try:
            logger.info("Executing DDL:\n%s", ddl.strip())
            bq_client.query(ddl).result()
        except Exception as exc:
            logger.warning("Optional BQML/ARIMA DDL skipped or failed: %s", exc)

    logger.info("Successfully onboarded and loaded USLR Digital Twin to BigQuery.")


if __name__ == "__main__":
    load_to_bigquery()
