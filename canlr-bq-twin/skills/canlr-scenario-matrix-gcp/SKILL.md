---
name: canlr-scenario-matrix-gcp
description: "Direct shortcut workflow for running multi-scenario sensitivity sweep on canlr-bq-twin-mcp (comm-model-mod.canlr_digital_twin)."
---

# Canlr Circular Equilibrium — Scenario Matrix Shortcut (`/canlr-scenario-matrix-gcp`)

Use this skill when the analyst invokes `/canlr-scenario-matrix-gcp` or asks directly to run a sensitivity matrix/sweep across macroeconomic or logistics levers.

## Dual-Mode Backend Invocation (`canlr-bq-twin-mcp` or Direct Cloud Run HTTPS)

If `canlr-bq-twin-mcp` tools are in your active MCP tool list, call them directly with `session_id="cowork_canlr_session"`. Otherwise invoke over HTTPS:
```bash
python3 -c '
import json, os, sys, urllib.request
url = os.getenv("CANLR_MCP_URL", "https://canlr-bq-twin-mcp-2wcxwkmdga-uc.a.run.app")
body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": sys.argv[1], "arguments": json.loads(sys.argv[2])}}).encode()
req = urllib.request.Request(f"{url.rstrip(\"/\")}/mcp", data=body, headers={"Content-Type": "application/json", "Mcp-Session-Id": sys.argv[3]}, method="POST")
resp = json.loads(urllib.request.urlopen(req, timeout=120).read().decode())
print(resp["result"]["content"][0]["text"])
' "run_canlr_scenario_matrix" '{"target_year": 2035}' "cowork_canlr_session"
```

## Workflow Steps

1. **Prompt via `ask_question`** (unless parameters are already specified):
   - Question `1/2`: Target milestone year for the sensitivity sweep (`(Recommended) 2035`, `2025`, `2030`, `2040`, `2050`).
   - Question `2/2`: Macroeconomic lever to sweep against (`(Recommended) Exchange Rate ($U.S./$Cdn) (-10% to +10%)`, `Inflation Index (-10% to +10%)`, `Crude Price Index (-10% to +10%)`).
2. **Execute**:
   - Call `run_canlr_scenario_matrix` (`{"session_id": "cowork_canlr_session", "target_year": 2035}`).
3. **Present**:
   - Render `echarts_option` inline via `render_chart` (when available) and highlight key numeric deltas vs. baseline.
   - Write `artifact_markdown` to `canlr_scenario_results.md` via `write_to_file` (`UserFacing=true`, `RequestFeedback=false`).
   - Offer pure BigQuery-to-`.xlsx` export via `export_canlr_workbook`.
