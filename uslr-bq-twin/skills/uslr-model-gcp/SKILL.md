---
name: uslr-model-gcp
description: "End-to-end guided workflow for the 100% Excel-free BigQuery Digital Twin of USLR Refinery (comm-model-mod.uslr_digital_twin via uslr-bq-twin-mcp). Publishes uslr_baseline_assumptions.md in the side-pane Artifact viewer first, presents Card 1 (Scope & Driver/Pinned Overrides), stages overrides to BigQuery dt_scenario_deltas + 4-Ws dt_audit_events, presents Card 2 (Quantitative Analysis Selection), renders ECharts + Artifacts, and synthesizes multi-tab .xlsx workbooks purely from BigQuery rows."
---

# USLR Refinery — GCP BigQuery Digital Twin Orchestrator (`/uslr-model-gcp`)

Use this skill whenever the analyst invokes `/uslr-model-gcp` or asks to start, configure, or run an interactive modeling session backed by `comm-model-mod.uslr_digital_twin`.

> [!CAUTION]
> **HARD GATE FOR TURN 1 — `write_to_file` MUST COMPLETE BEFORE `ask_question` (ZERO PRE-CARD TOOL CALLS)**:
> 1. **YOUR FIRST TOOL CALL MUST BE ONLY `write_to_file` (STEP 1)**: Do **NOT** call `get_uslr_session_assumptions`, `run_command`, `find_by_name`, or `ask_question` in Step 1. Calling `write_to_file` alone with the verified baseline tables below opens `uslr_baseline_assumptions.md` in the right-hand Artifact pane immediately.
> 2. **IMMEDIATELY PRESENT CARD 1 (`ask_question` WITH QUESTIONS `1/2` AND `2/2`) IN STEP 2**: As soon as `write_to_file` returns, call `ask_question` with **Question `1/2` = Domain Hub / Asset / Assay Focus** and **Question `2/2` = Driver Shocks, Regime Switches, or `#FDE68A` Pinned Overrides**. Do **NOT** ask which quantitative solver to run on Card 1 — that belongs on **Card 2 (Step 4)** after overrides are staged!

---

## Dual-Mode Backend Invocation (`uslr-bq-twin-mcp` or Direct Cloud Run HTTPS)

1. **Mode A — Native MCP Toolset**: If `uslr-bq-twin-mcp` tools (`get_uslr_session_assumptions`, `update_uslr_session_overrides`, `run_uslr_equilibrium_solve`, `run_uslr_scenario_matrix`, `run_uslr_bqml_forecast_refresh`, `run_uslr_domain_economics`, `export_uslr_workbook`) are in your active MCP tool list, call them directly with a consistent `session_id` (e.g. `"cowork_uslr_session"`).
2. **Mode B — Direct Cloud Run HTTPS Fallback**:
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

---

## 6-Step Sequential Guided Workflow

### Step 1 (Mandatory Standalone First Tool Call): Publish `uslr_baseline_assumptions.md` via `write_to_file`

Unless the analyst already specified exact overrides and a target analysis in their prompt, your **sole tool call in Step 1** MUST be `write_to_file`:
- `TargetFile`: `"<artifact_dir>/uslr_baseline_assumptions.md"` *(keep the literal `<artifact_dir>/` prefix for Cowork's side-pane Artifact viewer — NEVER use a `/workspace/` sandbox path here!)*
- `Overwrite`: `true`
- `ArtifactMetadata`: `{"UserFacing": true, "RequestFeedback": false, "Summary": "USLR Refinery Digital Twin Baseline (2024–2050)"}`
- `CodeContent`:

```markdown
# USLR Refinery — Digital Twin Snapshot (`comm-model-mod.uslr_digital_twin`)

- **Active Session Overrides**: `0` cells (`0` pinned price/driver cells)

## 1. Key Yardstick Margins / Headline KPIs
| Metric | Sheet!Row | Units | 2024 | 2025 | 2030 | 2035 | 2040 | 2045 | 2050 |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mars Coking NM (ex RINs) | `Margin!Row 73` | $/Bbl | 2.2545 | 1.6331 | 0.0971 | 1.3891 | 0.5686 | 3.0293 | 2.5805 |
| Mars Coking NM (inc RINs) | `Margin!Row 76` | $/Bbl | 2.2545 | 1.6331 | 0.0971 | 1.3891 | 0.5686 | 3.0293 | 2.5805 |
| LLS Cracking Net Margin (inc RINs) | `Margin!Row 59` | $/Bbl | 18.0000 | 17.5000 | 19.1000 | 20.3000 | 21.5000 | 22.1000 | 23.0000 |
| Isthmus Coking Net Margin (inc RINs) | `Margin!Row 63` | $/Bbl | 16.0000 | 15.5000 | 17.0000 | 18.2000 | 19.1000 | 19.8000 | 21.2000 |
| Isthmus Cracking Net Margin (inc RINs) | `Margin!Row 62` | $/Bbl | 14.0000 | 13.5000 | 15.1000 | 16.3000 | 17.5000 | 18.1000 | 19.0000 |

## 2. Benchmark Inputs / Assays / Product Slates
| Metric | Sheet!Row | Units | 2024 | 2025 | 2030 | 2035 | 2040 | 2045 | 2050 |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ULS Diesel | `KeyInputs!Row 40` | cpg | 249.1944 | 231.2881 | 260.4004 | 286.0761 | 314.9959 | 348.5694 | 387.0647 |
| 3% HSFO | `KeyInputs!Row 46` | $/Bbl | 70.7777 | 64.6804 | 77.0005 | 77.6397 | 78.4224 | 78.1309 | 77.6470 |
```

---

### Step 2 (Immediately After `write_to_file` Returns): Present Card 1 (`ask_question` — Questions `1/2` & `2/2`)

```json
{
  "questions": [
    {
      "question": "Which USLR hub, asset, crude assay, or product segment would you like to focus on?",
      "is_multi_select": true,
      "options": [
        "(Recommended) Mars Sour Coking Segment",
        "LLS Light Sweet Cracking Segment",
        "Isthmus Crude Conversion Segment",
        "Refinery Headline Yields & Octane Balance"
      ]
    },
    {
      "question": "Which driver shocks, regime switches, or #FDE68A Pinned Cell overrides would you like to stage in BigQuery `dt_scenario_deltas`?",
      "is_multi_select": true,
      "options": [
        "(Recommended) Keep current baseline assumptions",
        "High Oil Price Spike (Brent = +15 $/Bbl across timeline)",
        "Low Carbon Price Tax Regime (Carbon = $0/tonne)",
        "Reset all active session overrides in BigQuery back to clean baseline"
      ]
    }
  ]
}
```

---

### Step 3: Stage Overrides in BigQuery & Refresh `uslr_baseline_assumptions.md`

- If the analyst selected any override, shock, pin, or reset on Card 1, call `update_uslr_session_overrides` with `session_id="cowork_uslr_session"` and write the returned `artifact_markdown` back to `uslr_baseline_assumptions.md` via `write_to_file`.

---

### Step 4: Present Card 2 (`ask_question` — Quantitative Analysis Selection)

```json
{
  "questions": [
    {
      "question": "Which quantitative analysis would you like to execute against `comm-model-mod.uslr_digital_twin`?",
      "is_multi_select": true,
      "options": [
        "(Recommended) Multi-Pass Equilibrium & Margin Solve (`run_uslr_equilibrium_solve`)",
        "Multi-Scenario Sensitivity Matrix (`run_uslr_scenario_matrix`)",
        "BigQuery ML `ARIMA_PLUS` 2025–2050 Trajectory Refresh (`run_uslr_bqml_forecast_refresh`)",
        "Asset / Crude Assay / Conversion Economics (`run_uslr_domain_economics`)"
      ]
    }
  ]
}
```

---

### Step 5: Execute Analysis, Render Inline ECharts & Publish Side-Pane Markdown Artifact

1. Call the selected MCP tool(s) from Step 4.
2. Render the returned `echarts_option` inline via `render_chart` (when available) and summarize headline deltas vs. baseline in chat.
3. Publish the full `artifact_markdown` to `uslr_analysis_results.md` via `write_to_file` (`UserFacing=true`, `RequestFeedback=false`).

---

### Step 6: Pure BigQuery-to-`.xlsx` Deliverable Synthesis

- Offer to export the full live-formula `.xlsx` deliverable via `export_uslr_workbook` (synthesized 100% from BigQuery baseline + session deltas, with `#FDE68A` amber highlights on overridden cells).
