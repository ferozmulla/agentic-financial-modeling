import os
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from canlr_bq_twin.config import settings
from canlr_bq_twin.xlsx_compiler import compile_workbook_cached, split_a1
from canlr_bq_twin.solver_engine import SolverEngine
from canlr_bq_twin.mcp_app import app

# Create FastAPI TestClient
client = TestClient(app)


@pytest.fixture(scope="module")
def compiled_wb():
    """Module-scoped cached workbook compilation."""
    wb_path = os.environ.get("ONBOARD_SEED_WORKBOOK_PATH", settings.workbook_path)
    # Compile the workbook once
    wb = compile_workbook_cached(
        xlsx_path_str=str(wb_path),
        workbook_id=settings.workbook_id,
        version_id=settings.base_version_id,
    )
    return wb


def test_workbook_compilation(compiled_wb):
    """Verify that sheet names and structures compile correctly."""
    assert len(compiled_wb.sheet_names) > 0
    assert "Links In" in compiled_wb.sheet_names
    assert "Chicago" in compiled_wb.sheet_names


def test_solver_engine_parity(compiled_wb):
    """Verify numeric parity of SolverEngine evaluations against baseline workbook values."""
    engine = SolverEngine(compiled_wb)

    # Let's check some values we know the exact baseline numbers for
    # Exchange rate row 8 in Links In for 2024 (column 43 is AQ)
    ex_2024 = engine.evaluate_cell("Links In", "AQ8")
    assert abs(ex_2024 - 0.7345) <= 1e-4

    # Inflation index row 10 in Links In for 2025 (column 44 is AR)
    inf_2025 = engine.evaluate_cell("Links In", "AR10")
    assert abs(inf_2025 - 1.0420) <= 1e-4

    # Chicago WTI row 96 for 2030 (column 49 is AW)
    wti_2030 = engine.evaluate_cell("Chicago", "AW96")
    assert abs(wti_2030 - 96.6116) <= 1e-4

    # Chicago Athabasca Dilbit row 180 for 2035 (column 54 is BB)
    dil_2035 = engine.evaluate_cell("Chicago", "BB180")
    assert abs(dil_2035 - 98.9918) <= 1e-4


def test_solver_engine_with_override(compiled_wb):
    """Verify that overrides propagate dynamically and correctly."""
    # Let's override 2024 Exchange Rate (Links In!AQ8) to 0.85
    overlays = {
        ("Links In", "AQ8"): 0.85
    }
    engine = SolverEngine(compiled_wb, overlays)

    # Links In exchange rate should equal override
    assert engine.evaluate_cell("Links In", "AQ8") == 0.85

    # Chicago exchange rate (which has formula ='Links In'!AQ8) should also evaluate to 0.85!
    assert engine.evaluate_cell("Chicago", "AQ8") == 0.85


def test_mcp_health_endpoint():
    """Verify that health endpoint responds with success."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "canlr-bq-twin-mcp"


def test_mcp_tool_list():
    """Verify that the standard 7 MCP tools are registered and described correctly."""
    payload = {
        "jsonrpc": "2.0",
        "method": "tools/list",
        "params": {},
        "id": 1
    }
    response = client.post("/mcp", json=payload)
    assert response.status_code == 200
    res = response.json()
    assert "result" in res
    tools = res["result"]["tools"]
    assert len(tools) == 7

    tool_names = [t["name"] for t in tools]
    expected_tools = [
        "get_canlr_session_assumptions",
        "update_canlr_session_overrides",
        "run_canlr_equilibrium_solve",
        "run_canlr_scenario_matrix",
        "run_canlr_bqml_forecast_refresh",
        "run_canlr_domain_economics",
        "export_canlr_workbook"
    ]
    for t in expected_tools:
        assert t in tool_names


def test_mcp_get_session_assumptions():
    """Verify Tool 1: get_canlr_session_assumptions."""
    payload = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "get_canlr_session_assumptions",
            "arguments": {
                "session_id": "test_session_1"
            }
        },
        "id": 1
    }
    response = client.post("/mcp", json=payload)
    assert response.status_code == 200
    res = response.json()
    assert "error" not in res
    text = res["result"]["content"][0]["text"]
    import json
    data = json.loads(text)
    assert data["session_id"] == "test_session_1"
    assert "artifact_markdown" in data
    assert "milestone_tables" in data


def test_mcp_update_session_overrides():
    """Verify Tool 2: update_canlr_session_overrides."""
    payload = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "update_canlr_session_overrides",
            "arguments": {
                "session_id": "test_session_1",
                "driver_overrides": {
                    "Links In!AQ8": 0.80
                },
                "why_context": "Test override update"
            }
        },
        "id": 1
    }
    response = client.post("/mcp", json=payload)
    assert response.status_code == 200
    res = response.json()
    assert "error" not in res
    text = res["result"]["content"][0]["text"]
    import json
    data = json.loads(text)
    assert data["status"] == "success"
    assert data["overrides_saved"] == 1


def test_mcp_equilibrium_solve():
    """Verify Tool 3: run_canlr_equilibrium_solve."""
    payload = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "run_canlr_equilibrium_solve",
            "arguments": {
                "session_id": "test_session_1"
            }
        },
        "id": 1
    }
    response = client.post("/mcp", json=payload)
    assert response.status_code == 200
    res = response.json()
    assert "error" not in res
    text = res["result"]["content"][0]["text"]
    import json
    data = json.loads(text)
    assert "echarts_option" in data
    assert "artifact_markdown" in data


def test_mcp_scenario_matrix():
    """Verify Tool 4: run_canlr_scenario_matrix."""
    payload = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "run_canlr_scenario_matrix",
            "arguments": {
                "session_id": "test_session_1",
                "target_year": 2035
            }
        },
        "id": 1
    }
    response = client.post("/mcp", json=payload)
    assert response.status_code == 200
    res = response.json()
    assert "error" not in res
    text = res["result"]["content"][0]["text"]
    import json
    data = json.loads(text)
    assert "echarts_option" in data
    assert "artifact_markdown" in data


def test_mcp_bqml_forecast_refresh():
    """Verify Tool 5: run_canlr_bqml_forecast_refresh."""
    payload = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "run_canlr_bqml_forecast_refresh",
            "arguments": {
                "session_id": "test_session_1",
                "apply_to_session": True
            }
        },
        "id": 1
    }
    response = client.post("/mcp", json=payload)
    assert response.status_code == 200
    res = response.json()
    assert "error" not in res
    text = res["result"]["content"][0]["text"]
    import json
    data = json.loads(text)
    assert data["applied"] is True
    assert "echarts_option" in data


def test_mcp_domain_economics():
    """Verify Tool 6: run_canlr_domain_economics."""
    payload = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "run_canlr_domain_economics",
            "arguments": {
                "session_id": "test_session_1",
                "target_year": 2035
            }
        },
        "id": 1
    }
    response = client.post("/mcp", json=payload)
    assert response.status_code == 200
    res = response.json()
    assert "error" not in res
    text = res["result"]["content"][0]["text"]
    import json
    data = json.loads(text)
    assert "crude_economics" in data
    assert "tariff_economics" in data


def test_mcp_workbook_export(tmp_path):
    """Verify Tool 7: export_canlr_workbook and file download."""
    # Set settings export dir to tmp_path to run extremely fast in pytest sandbox
    settings.export_dir = tmp_path
    
    payload = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "export_canlr_workbook",
            "arguments": {
                "session_id": "test_session_1",
                "filename": "pytest_test_export.xlsx"
            }
        },
        "id": 1
    }
    response = client.post("/mcp", json=payload)
    assert response.status_code == 200
    res = response.json()
    assert "error" not in res
    text = res["result"]["content"][0]["text"]
    import json
    data = json.loads(text)
    assert data["status"] == "success"
    
    # Download exported file via HTTP route
    download_url = data["download_url"]
    dl_response = client.get(download_url)
    assert dl_response.status_code == 200
    assert len(dl_response.content) > 1000  # valid zip archive size
