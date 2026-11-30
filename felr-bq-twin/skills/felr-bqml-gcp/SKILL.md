---
name: felr-bqml-gcp
description: "Direct shortcut workflow for BigQuery ML ARIMA_PLUS forecast refresh on felr-bq-twin-mcp (comm-model-mod.felr_digital_twin)."
---

# FELR — BigQuery ML ARIMA_PLUS Forecast Refresh (`/felr-bqml-gcp`)

Use this skill when the analyst invokes `/felr-bqml-gcp` or asks directly to refresh the time-series forecasting model.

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
' "run_felr_bqml_forecast_refresh" '{"apply_to_session": true}' "cowork_felr_session"
```

## Workflow Steps

1. **Prompt via `ask_question`** (unless parameters are already specified):
   - Question `1/2`: Apply to active session (`(Recommended) Apply forecast as active overrides`, `Do not apply, view comparison only`).
   - Question `2/2`: Optional driver shock (`(Recommended) Keep clean BQML projection`, `Reset session to baseline first`).
2. **Execute**:
   - If a reset was selected, call `update_felr_session_overrides` first.
   - Call `run_felr_bqml_forecast_refresh` (`{"session_id": "cowork_felr_session", "apply_to_session": true}`).
3. **Present**:
   - Render `echarts_option` inline via `render_chart` (when available) and highlight key numeric deltas.
   - Write `artifact_markdown` to `felr_bqml_results.md` via `write_to_file` (`UserFacing=true`, `RequestFeedback=false`).
   - Offer pure BigQuery-to-`.xlsx` export via `export_felr_workbook`.
