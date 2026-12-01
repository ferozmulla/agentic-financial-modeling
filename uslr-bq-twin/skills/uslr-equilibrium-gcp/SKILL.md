---
name: uslr-equilibrium-gcp
description: "Direct shortcut workflow for Equilibrium Solve on uslr-bq-twin-mcp (comm-model-mod.uslr_digital_twin)."
---

# USLR Refinery — Equilibrium Solve (`/uslr-equilibrium-gcp`)

Use this skill when the analyst invokes `/uslr-equilibrium-gcp` or asks directly for the deterministic USLR Refinery multi-pass circular equilibrium solver.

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
   - Question `1/2`: Maximum circular iterations (`(Recommended) 10 iterations`, `5`, `25`, `1`).
   - Question `2/2`: Optional driver shock or `#FDE68A` pinned cell override (`(Recommended) Run on active session / baseline`, `High Oil Price Spike`, `Reset session to baseline first`).
2. **Execute**:
   - If overrides or a reset were selected, call `update_uslr_session_overrides` first.
   - Call `run_uslr_equilibrium_solve` (`{"session_id": "cowork_uslr_session", "max_iterations": 10}`).
3. **Present**:
   - Render `echarts_option` inline via `render_chart` (when available) and highlight key numeric deltas vs. baseline.
   - Write `artifact_markdown` to `uslr_equilibrium_results.md` via `write_to_file` (`UserFacing=true`, `RequestFeedback=false`).
   - Offer pure BigQuery-to-`.xlsx` export via `export_uslr_workbook`.
