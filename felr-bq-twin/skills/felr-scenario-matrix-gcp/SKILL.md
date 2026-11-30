---
name: felr-scenario-matrix-gcp
description: "Direct shortcut workflow for multi-scenario sensitivity sweep matrix on felr-bq-twin-mcp (comm-model-mod.felr_digital_twin)."
---

# FELR — Multi-Scenario Sensitivity Sweep Matrix (`/felr-scenario-matrix-gcp`)

Use this skill when the analyst invokes `/felr-scenario-matrix-gcp` or asks directly for a multi-scenario price sweep.

## Dual-Mode Backend Invocation (`felr-bq-twin-mcp` or Direct Cloud Run HTTPS)

If `felr-bq-twin-mcp` tools are in your active MCP tool list, call them directly with `session_id="cowork_felr_session"`. Otherwise invoke over HTTPS:
```bash
python3 -c '
import json, os, sys, urllib.request
url = os.getenv("FELR_MCP_URL", "https://felr-bq-twin-mcp-2wcxwkmdga-uc.a.run.app")
body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": sys.argv[1], "arguments": json.loads(sys.argv[2])}}).encode()
req = urllib.request.Request(f"{url.rstrip(\"/\")}/mcp", data=body, headers={"Content-Type": "application/json", "Mcp-Session-Id": sys.argv[3]}, method="POST")
resp = json.loads(urllib.request.urlopen(req, timeout=120).read().decode())
print(resp["result"]["content"][0]["text"])
' "run_felr_scenario_matrix" '{"target_year": 2035}' "cowork_felr_session"
```

## Workflow Steps

1. **Prompt via `ask_question`** (unless parameters are already specified):
   - Question `1/2`: Target milestone year (`(Recommended) 2035`, `2030`, `2040`, `2050`).
   - Question `2/2`: Optional driver shock or `#FDE68A` pinned cell override (`(Recommended) Run on active session / baseline`, `Reset session to baseline first`).
2. **Execute**:
   - If overrides or a reset were selected, call `update_felr_session_overrides` first.
   - Call `run_felr_scenario_matrix` (`{"session_id": "cowork_felr_session", "target_year": 2035}`).
3. **Present**:
   - Render `echarts_option` inline via `render_chart` (when available) and highlight key numeric delates.
   - Write `artifact_markdown` to `felr_scenario_results.md` via `write_to_file` (`UserFacing=true`, `RequestFeedback=false`).
   - Offer pure BigQuery-to-`.xlsx` export via `export_felr_workbook`.
