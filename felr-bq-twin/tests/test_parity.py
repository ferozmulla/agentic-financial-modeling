"""Module-cached pytest numeric parity, 7-tool MCP, and OpenXML synthesizer suite."""

from __future__ import annotations

import os
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from felr_bq_twin.xlsx_compiler import compile_workbook_cached
from felr_bq_twin.solver_engine import SolverEngine
from felr_bq_twin.bq_store import DigitalTwinStore
from felr_bq_twin.mcp_app import app, store_instance, solver_instance


@pytest.fixture(scope="module")
def shared_workbook():
    """Module-scoped cached workbook compilation."""
    wb_path = os.environ.get(
        "ONBOARD_SEED_WORKBOOK_PATH",
        "/workspace/.agent/job/input/Felr202409_remediated.xlsx"
    )
    # Compile subset to speed up execution
    return compile_workbook_cached(wb_path, "felr", "baseline", sheets_subset=("Crude",))


@pytest.fixture
def client():
    """TestClient for verifying FastAPI endpoints."""
    return TestClient(app)


def test_numeric_parity_baseline(shared_workbook):
    """Verify that evaluated solver values match pre-compiled Excel values precisely."""
    engine = SolverEngine()
    # Ensure it uses our already-cached compiled workbook from fixture
    engine._compiled = shared_workbook
    
    # Run solver without any overrides
    res = engine.run_equilibrium_solve("test_session_clean")
    
    assert res["passed"] is True
    assert len(res["series_rows"]) > 0
    
    # Check a specific key KPI: Dubai Spot row 88 for 2035 should be around 93.09
    dubai_row = next(r for r in res["series_rows"] if r["metric"] == "Dubai, Spot")
    assert dubai_row is not None
    
    val_2035 = dubai_row["values"][2035]
    # Check parity against the expected value (around 93.09083)
    assert abs(val_2035 - 93.09083546) < 1e-4


def test_mcp_get_assumptions(client):
    """Verify get_felr_session_assumptions returns standard schemas and baseline tables."""
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "get_felr_session_assumptions",
            "arguments": {"session_id": "test_mcp_session"}
        }
    }
    resp = client.post("/mcp", json=payload)
    assert resp.status_code == 200
    res_body = resp.json()
    assert "result" in res_body
    text_content = res_body["result"]["content"][0]["text"]
    data = json_loads_safe(text_content)
    assert data["session_id"] == "test_mcp_session"
    assert "series_rows" in data


def test_mcp_update_overrides(client):
    """Verify update_felr_session_overrides stores overrides in store and records audit."""
    payload = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "update_felr_session_overrides",
            "arguments": {
                "session_id": "test_mcp_session",
                "driver_overrides": {"Crude!Dubai_Spot": 100.0},
                "why_context": "Testing override staging"
            }
        }
    }
    resp = client.post("/mcp", json=payload)
    assert resp.status_code == 200
    res_body = resp.json()
    text_content = res_body["result"]["content"][0]["text"]
    data = json_loads_safe(text_content)
    assert data["passed"] is True
    assert data["staged_count"] == 1


def test_mcp_equilibrium_solve(client):
    """Verify run_felr_equilibrium_solve tool execution and returned rendering components."""
    payload = {
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {
            "name": "run_felr_equilibrium_solve",
            "arguments": {
                "session_id": "test_mcp_session",
                "max_iterations": 5
            }
        }
    }
    resp = client.post("/mcp", json=payload)
    assert resp.status_code == 200
    res_body = resp.json()
    text_content = res_body["result"]["content"][0]["text"]
    data = json_loads_safe(text_content)
    assert "echarts_option" in data
    assert "artifact_markdown" in data


def test_mcp_scenario_matrix(client):
    """Verify run_felr_scenario_matrix returns standard categories and comparison maps."""
    payload = {
        "jsonrpc": "2.0",
        "id": 4,
        "method": "tools/call",
        "params": {
            "name": "run_felr_scenario_matrix",
            "arguments": {
                "session_id": "test_mcp_session",
                "target_year": 2035
            }
        }
    }
    resp = client.post("/mcp", json=payload)
    assert resp.status_code == 200
    res_body = resp.json()
    text_content = res_body["result"]["content"][0]["text"]
    data = json_loads_safe(text_content)
    assert "series_map" in data
    assert "echarts_option" in data


def test_mcp_bqml_forecast_refresh(client):
    """Verify run_felr_bqml_forecast_refresh triggers model projections and returns comparison."""
    payload = {
        "jsonrpc": "2.0",
        "id": 5,
        "method": "tools/call",
        "params": {
            "name": "run_felr_bqml_forecast_refresh",
            "arguments": {
                "session_id": "test_mcp_session",
                "apply_to_session": False
            }
        }
    }
    resp = client.post("/mcp", json=payload)
    assert resp.status_code == 200
    res_body = resp.json()
    text_content = res_body["result"]["content"][0]["text"]
    data = json_loads_safe(text_content)
    assert len(data["series_rows"]) == 2


def test_mcp_domain_economics(client):
    """Verify run_felr_domain_economics evaluates assays and returns ECharts options."""
    payload = {
        "jsonrpc": "2.0",
        "id": 6,
        "method": "tools/call",
        "params": {
            "name": "run_felr_domain_economics",
            "arguments": {
                "session_id": "test_mcp_session",
                "target_year": 2035
            }
        }
    }
    resp = client.post("/mcp", json=payload)
    assert resp.status_code == 200
    res_body = resp.json()
    text_content = res_body["result"]["content"][0]["text"]
    data = json_loads_safe(text_content)
    assert "spreads" in data
    assert "echarts_option" in data


def test_mcp_workbook_export(client, tmp_path):
    """Verify export_felr_workbook synthesizes openpyxl spreadsheet cleanly to temporary path."""
    # Override settings export_dir to tmp_path for test isolation
    from felr_bq_twin.config import settings
    original_dir = settings.export_dir
    settings.export_dir = tmp_path
    
    try:
        payload = {
            "jsonrpc": "2.0",
            "id": 7,
            "method": "tools/call",
            "params": {
                "name": "export_felr_workbook",
                "arguments": {
                    "session_id": "test_mcp_session",
                    "filename": "test_export_out.xlsx"
                }
            }
        }
        resp = client.post("/mcp", json=payload)
        assert resp.status_code == 200
        res_body = resp.json()
        text_content = res_body["result"]["content"][0]["text"]
        data = json_loads_safe(text_content)
        
        assert data["passed"] is True
        export_file = Path(data["local_path"])
        assert export_file.is_file()
        assert export_file.stat().st_size > 0
    finally:
        settings.export_dir = original_dir


def json_loads_safe(text: str) -> dict:
    import json
    return json.loads(text)
