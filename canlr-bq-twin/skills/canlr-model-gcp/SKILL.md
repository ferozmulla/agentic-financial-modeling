---
name: canlr-model-gcp
description: "Guided end-to-end workflow for the 100% Excel-free BigQuery Digital Twin of the Canlr Circular Equilibrium Time-Series Model (comm-model-mod.canlr_digital_twin via canlr-bq-twin-mcp). Publishes canlr_baseline_assumptions.md in the side-pane Artifact viewer first, presents Card 1 (Scope & Driver/Pinned Overrides), stages overrides to BigQuery dt_scenario_deltas + 4-Ws dt_audit_events, presents Card 2 (Quantitative Analysis Selection), renders ECharts + Artifacts, and synthesizes multi-tab .xlsx workbooks purely from BigQuery rows."
---

# Canlr Circular Equilibrium Model — GCP BigQuery Digital Twin Orchestrator (`/canlr-model-gcp`)

Use this skill whenever the analyst invokes `/canlr-model-gcp` or asks to start, configure, or run an interactive modeling session backed by the `comm-model-mod.canlr_digital_twin` dataset.

> [!CAUTION]
> **HARD GATE FOR TURN 1 — `write_to_file` MUST COMPLETE BEFORE `ask_question` (ZERO PRE-CARD TOOL CALLS)**:
> 1. **YOUR FIRST TOOL CALL MUST BE ONLY `write_to_file` (STEP 1)**: Do **NOT** call `get_canlr_session_assumptions`, `run_command`, `find_by_name`, or `ask_question` in Step 1. Calling `write_to_file` alone with the verified baseline tables below opens `canlr_baseline_assumptions.md` in the right-hand Artifact pane immediately.
> 2. **IMMEDIATELY PRESENT CARD 1 (`ask_question` WITH QUESTIONS `1/2` AND `2/2`) IN STEP 2**: As soon as `write_to_file` returns, call `ask_question` with **Question `1/2` = Domain Hub / Asset / Assay Focus** and **Question `2/2` = Driver Shocks, Regime Switches, or `#FDE68A` Pinned Overrides**. Do **NOT** ask which quantitative solver to run on Card 1 — that belongs on **Card 2 (Step 4)** after overrides are staged!

---

## Dual-Mode Backend Invocation (`canlr-bq-twin-mcp` or Direct Cloud Run HTTPS)

1. **Mode A — Native MCP Toolset**: If `canlr-bq-twin-mcp` tools (`get_canlr_session_assumptions`, `update_canlr_session_overrides`, `run_canlr_equilibrium_solve`, `run_canlr_scenario_matrix`, `run_canlr_bqml_forecast_refresh`, `run_canlr_domain_economics`, `export_canlr_workbook`) are in your active MCP tool list, call them directly with a consistent `session_id` (e.g. `"cowork_canlr_session"`).
2. **Mode B — Direct Cloud Run HTTPS Fallback**:
   ```bash
   python3 -c '
   import json, os, sys, urllib.request
   url = os.getenv("CANLR_MCP_URL", "https://canlr-bq-twin-mcp-2wcxwkmdga-uc.a.run.app")
   body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": sys.argv[1], "arguments": json.loads(sys.argv[2])}}).encode()
   req = urllib.request.Request(f"{url.rstrip(\"/\")}/mcp", data=body, headers={"Content-Type": "application/json", "Mcp-Session-Id": sys.argv[3]}, method="POST")
   resp = json.loads(urllib.request.urlopen(req, timeout=120).read().decode())
   print(resp["result"]["content"][0]["text"])
   ' "<tool_name>" '<json_args>' "cowork_canlr_session"
   ```

---

## 6-Step Sequential Guided Workflow

### Step 1 (Mandatory Standalone First Tool Call): Publish `canlr_baseline_assumptions.md` via `write_to_file`

Unless the analyst already specified exact overrides and a target analysis in their prompt, your **sole tool call in Step 1** MUST be `write_to_file`:
- `TargetFile`: `"<artifact_dir>/canlr_baseline_assumptions.md"`
- `Overwrite`: `true`
- `ArtifactMetadata`: `{"UserFacing": true, "RequestFeedback": false, "Summary": "Canlr Circular Equilibrium Model Digital Twin Baseline (2024–2050)"}`
- `CodeContent`: *(POPULATED WITH REAL PRE-EXTRACTED NUMBERS AND EXACT `Sheet!Row` COORDINATES FROM THE SOURCE WORKBOOK)*

```markdown
# Canlr Circular Equilibrium Model — Digital Twin Snapshot (`comm-model-mod.canlr_digital_twin`)

- **Active Session Overrides**: `0` cells (`0` pinned price/driver cells)

## 1. Key Yardstick Margins / Headline KPIs
| Metric | Sheet!Row | Units | 2024 | 2025 | 2030 | 2035 | 2040 | 2045 | 2050 |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Chicago WTI Price** | `Chicago!Row96` | USD/bbl | 88.89 | 81.32 | 96.61 | 103.79 | 110.80 | 119.36 | 129.19 |
| **Athabasca Dilbit Price** | `Chicago!Row180` | USD/bbl | 81.80 | 75.99 | 91.13 | 98.99 | 106.51 | 115.78 | 126.31 |
| **WTI-Dilbit Price Spread** | `Chicago!Row248` | USD/bbl | 7.08 | 5.33 | 5.48 | 4.80 | 4.29 | 3.58 | 2.88 |

## 2. Benchmark Inputs / Assays / Product Slates
| Metric | Sheet!Row | Units | 2024 | 2025 | 2030 | 2035 | 2040 | 2045 | 2050 |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Exchange Rate ($U.S./$Cdn)** | `Links In!Row8` | Ratio | 0.7345 | 0.7593 | 0.7988 | 0.8099 | 0.8220 | 0.8315 | 0.8532 |
| **Inflation Index (2020 = 1.0)** | `Links In!Row10` | Index | 1.0199 | 1.0420 | 1.1669 | 1.3057 | 1.4490 | 1.6094 | 1.7895 |
| **Crude Price Index** | `Links In!Row13` | Index | 4.3033 | 3.9931 | 4.6695 | 5.0126 | 5.3391 | 5.6729 | 6.0603 |
| **Express Light Pipeline Tariff** | `Tariffs!Row151` | USD/bbl | 2.6353 | 2.7109 | 2.9895 | 3.2388 | 3.4965 | 3.7687 | 4.0725 |
| **Express Heavy Pipeline Tariff** | `Tariffs!Row152` | USD/bbl | 3.0217 | 3.2670 | 3.5984 | 3.8969 | 4.2052 | 4.5312 | 4.8928 |
```

---

### Step 2 (Immediately After `write_to_file` Returns): Present Card 1 (`ask_question` — Questions `1/2` & `2/2`)

```json
{
  "questions": [
    {
      "question": "Which Canlr refinery hub, logistics pipeline route, or assay crude type would you like to focus on?",
      "is_multi_select": true,
      "options": [
        "(Recommended) Chicago Hub & Athabasca Dilbit Blend",
        "Wood River Refining & Light Express Pipeline Route",
        "Sarnia Refinery & Enbridge Logistics System",
        "Cushing Hub Benchmark Price Trajectories"
      ]
    },
    {
      "question": "Which driver shocks, macroeconomic regime switches, or #FDE68A Pinned Overrides would you like to stage in BigQuery dt_scenario_deltas?",
      "is_multi_select": true,
      "options": [
        "(Recommended) Keep current baseline assumptions",
        "High Exchange Rate Regime (Exchange Rate +10% across all milestone years)",
        "Severe Macro Inflation Shock (Inflation Index +15% across all milestone years)",
        "Reset all active session overrides in BigQuery back to clean baseline"
      ]
    }
  ]
}
```

---

### Step 3: Stage Overrides in BigQuery & Refresh `canlr_baseline_assumptions.md`

- If the analyst selected any override, shock, pin, or reset on Card 1, call `update_canlr_session_overrides` with `session_id="cowork_canlr_session"` and write the returned `artifact_markdown` back to `canlr_baseline_assumptions.md` via `write_to_file`.

---

### Step 4: Present Card 2 (`ask_question` — Quantitative Analysis Selection)

```json
{
  "questions": [
    {
      "question": "Which quantitative analysis would you like to execute against the live BigQuery Digital Twin?",
      "is_multi_select": true,
      "options": [
        "(Recommended) Multi-Pass Equilibrium & Margin Solve (run_canlr_equilibrium_solve)",
        "Multi-Scenario Sensitivity Matrix (run_canlr_scenario_matrix)",
        "BigQuery ML ARIMA_PLUS 2025–2050 Trajectory Refresh (run_canlr_bqml_forecast_refresh)",
        "Asset / Crude Assay / Conversion Economics (run_canlr_domain_economics)"
      ]
    }
  ]
}
```

---

### Step 5: Execute Analysis, Render Inline ECharts & Publish Side-Pane Markdown Artifact

1. Call the selected MCP tool(s) from Step 4.
2. Render the returned `echarts_option` inline via `render_chart` (when available) and summarize headline deltas vs. baseline in chat.
3. Publish the full `artifact_markdown` to `canlr_analysis_results.md` via `write_to_file` (`UserFacing=true`, `RequestFeedback=false`).

---

### Step 6: Pure BigQuery-to-`.xlsx` Deliverable Synthesis

- Offer to export the full live-formula `.xlsx` deliverable via `export_canlr_workbook` (synthesized 100% from BigQuery baseline + session deltas, with `#FDE68A` amber highlights on overridden cells).
