---
name: canlr-bqml-gcp
description: "Direct shortcut workflow for refreshing BigQuery ML ARIMA_PLUS forecasts on canlr-bq-twin-mcp (comm-model-mod.canlr_digital_twin)."
---

# Canlr Circular Equilibrium — BigQuery ML Trajectory Shortcut (`/canlr-bqml-gcp`)

Use this skill when the analyst invokes `/canlr-bqml-gcp` or asks directly to refresh the time-series trajectory forecasts using BigQuery ML `ARIMA_PLUS`.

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
' "run_canlr_bqml_forecast_refresh" '{"apply_to_session": true}' "cowork_canlr_session"
```

## Workflow Steps

1. **Prompt via `ask_question`** (unless parameters are already specified):
   - Question `1/2`: Apply BQML generated forecasts to the active session drivers? (`(Recommended) Yes, apply and solve`, `No, query forecasts as reference only`).
   - Question `2/2`: Select driver series to refresh (`(Recommended) Exchange Rate & WTI Price`, `Exchange Rate Only`, `WTI Price Only`).
2. **Execute**:
   - Call `run_canlr_bqml_forecast_refresh` (`{"session_id": "cowork_canlr_session", "apply_to_session": true}`).
3. **Present**:
   - Render `echarts_option` inline via `render_chart` (when available) and highlight key numeric deltas vs. baseline.
   - Write `artifact_markdown` to `canlr_bqml_results.md` via `write_to_file` (`UserFacing=true`, `RequestFeedback=false`).
   - Offer pure BigQuery-to-`.xlsx` export via `export_canlr_workbook`.
