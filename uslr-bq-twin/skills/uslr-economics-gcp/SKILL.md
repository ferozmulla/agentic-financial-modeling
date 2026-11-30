---
name: uslr-economics-gcp
description: "Direct shortcut workflow for Domain Economics on uslr-bq-twin-mcp (comm-model-mod.uslr_digital_twin)."
---

# USLR Refinery — Domain Economics (`/uslr-economics-gcp`)

Use this skill when the analyst invokes `/uslr-economics-gcp` or asks directly for the analysis and ranking of crude assay netbacks and margins.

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
   - Question `1/2`: Target milestone year for economics analysis (`(Recommended) 2035`, `2024`, `2025`, `2030`, `2045`, `2050`).
   - Question `2/2`: Optional driver shock or `#FDE68A` pinned cell override (`(Recommended) Mars Coking Return`, `LLS Cracking Margin`, `Isthmus Conversion Return`, `Reset session to baseline first`).
2. **Execute**:
   - If overrides or a reset were selected, call `update_uslr_session_overrides` first.
   - Call `run_uslr_domain_economics` (`{"session_id": "cowork_uslr_session", "target_year": 2035}`).
3. **Present**:
   - Render `echarts_option` inline via `render_chart` (when available) and highlight key numeric deltas vs. baseline.
   - Write `artifact_markdown` to `uslr_economics_results.md` via `write_to_file` (`UserFacing=true`, `RequestFeedback=false`).
   - Offer pure BigQuery-to-`.xlsx` export via `export_uslr_workbook`.
