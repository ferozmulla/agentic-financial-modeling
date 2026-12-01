---
name: uslr-bqml-gcp
description: "Direct shortcut workflow for BQML Forecast Refresh on uslr-bq-twin-mcp (comm-model-mod.uslr_digital_twin)."
---

# USLR Refinery — BQML Forecast Refresh (`/uslr-bqml-gcp`)

Use this skill when the analyst invokes `/uslr-bqml-gcp` or asks directly for the live BigQuery ML ARIMA_PLUS model forecast and trajectory update.

## Dual-Mode Backend Invocation (`uslr-bq-twin-mcp` or Direct Cloud Run HTTPS)

If `uslr-bq-twin-mcp` tools are in your active MCP tool list, call them directly with `session_id="cowork_uslr_session"`. Otherwise invoke over HTTPS:
```bash
python3 -c '
import json, os, sys, urllib.request
url = os.getenv("USLR_MCP_URL", "https://uslr-bq-twin-mcp-2wcxwkmdga-uc.a.run.app")
body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": sys.argv[1], "arguments": json.loads(sys.argv[2])}}).encode()
req = urllib.request.Request(f"{url.rstrip(\"/\")}/mcp", data=body, headers={"Content-Type": "application/json", "Mcp-Session-Id": sys.argv[3]}, method="POST")
resp = json.loads(urllib.request.urlopen(req, timeout=120).read().decode())
print(resp["result"]["content"][0]["text"])
' "<tool_name>" '<json_args>' "cowork_uslr_session"
```

## Workflow Steps

1. **Prompt via `ask_question`** (unless parameters are already specified):
   - Question `1/2`: Target horizon year / domain scope (`(Recommended) All price series`, `ULS Diesel only`, `3% HSFO only`).
   - Question `2/2`: Optional driver shock or `#FDE68A` pinned cell override (`(Recommended) Apply forecast values directly as session overrides`, `Query-only without overriding`, `Reset session to baseline first`).
2. **Execute**:
   - If overrides or a reset were selected, call `update_uslr_session_overrides` first.
   - Call `run_uslr_bqml_forecast_refresh` (`{"session_id": "cowork_uslr_session", "apply_to_session": true}`).
3. **Present**:
   - Render `echarts_option` inline via `render_chart` (when available) and highlight key numeric deltas vs. baseline.
   - Write `artifact_markdown` to `uslr_bqml_results.md` via `write_to_file` (`UserFacing=true`, `RequestFeedback=false`).
   - Offer pure BigQuery-to-`.xlsx` export via `export_uslr_workbook`.
