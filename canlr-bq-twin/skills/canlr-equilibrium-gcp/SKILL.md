---
name: canlr-equilibrium-gcp
description: "Direct shortcut workflow for running the multi-pass Circular/DAG Solver on canlr-bq-twin-mcp (comm-model-mod.canlr_digital_twin)."
---

# Canlr Circular Equilibrium — Solver Shortcut (`/canlr-equilibrium-gcp`)

Use this skill when the analyst invokes `/canlr-equilibrium-gcp` or asks directly to run a full multi-pass model solve of the Canlr circular equilibrium time-series model.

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
' "run_canlr_equilibrium_solve" '{"max_iterations": 10}' "cowork_canlr_session"
```

## Workflow Steps

1. **Prompt via `ask_question`** (unless parameters are already specified):
   - Question `1/2`: Maximum solver iterations to run (`(Recommended) 10 Iterations`, `20 Iterations`, `1 Iteration (1-pass relaxation)`).
   - Question `2/2`: Optional driver shock or `#FDE68A` pinned cell override (`(Recommended) Run on active session / baseline`, `Apply temporary High Exchange Rate shock (+10%)`, `Reset session to clean baseline first`).
2. **Execute**:
   - If overrides or a reset were selected, call `update_canlr_session_overrides` first.
   - Call `run_canlr_equilibrium_solve` (`{"session_id": "cowork_canlr_session", "max_iterations": 10}`).
3. **Present**:
   - Render `echarts_option` inline via `render_chart` (when available) and highlight key numeric deltas vs. baseline.
   - Write `artifact_markdown` to `canlr_equilibrium_results.md` via `write_to_file` (`UserFacing=true`, `RequestFeedback=false`).
   - Offer pure BigQuery-to-`.xlsx` export via `export_canlr_workbook`.
