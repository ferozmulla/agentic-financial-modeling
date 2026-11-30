---
name: felr-model-gcp
description: "End-to-end guided workflow for the 100% Excel-free BigQuery Digital Twin of FELR Far East Long Range Price Model (comm-model-mod.felr_digital_twin via felr-bq-twin-mcp). Publishes felr_baseline_assumptions.md in the side-pane Artifact viewer first, presents Card 1 (Scope & Driver/Pinned Overrides), stages overrides to BigQuery dt_scenario_deltas + 4-Ws dt_audit_events, presents Card 2 (Quantitative Analysis Selection), renders ECharts + Artifacts, and synthesizes multi-tab .xlsx workbooks purely from BigQuery rows."
---

# FELR Far East Long Range Price Model — GCP BigQuery Digital Twin Orchestrator (`/felr-model-gcp`)

Use this skill whenever the analyst invokes `/felr-model-gcp` or asks to start, configure, or run an interactive modeling session backed by the FELR Far East Long Range Price Model.

> [!CAUTION]
> **HARD GATE FOR TURN 1 — `write_to_file` MUST COMPLETE BEFORE `ask_question` (ZERO PRE-CARD TOOL CALLS)**:
> 1. **YOUR FIRST TOOL CALL MUST BE ONLY `write_to_file` (STEP 1)**: Do **NOT** call `get_felr_session_assumptions`, `run_command`, `find_by_name`, or `ask_question` in Step 1. Calling `write_to_file` alone with the verified baseline tables below opens `felr_baseline_assumptions.md` in the right-hand Artifact pane immediately.
> 2. **IMMEDIATELY PRESENT CARD 1 (`ask_question` WITH QUESTIONS `1/2` AND `2/2`) IN STEP 2**: As soon as `write_to_file` returns, call `ask_question` with **Question `1/2` = Domain Hub / Asset / Assay Focus** and **Question `2/2` = Driver Shocks, Regime Switches, or `#FDE68A` Pinned Overrides**. Do **NOT** ask which quantitative solver to run on Card 1 — that belongs on **Card 2 (Step 4)** after overrides are staged!

---

## Dual-Mode Backend Invocation (`felr-bq-twin-mcp` or Direct Cloud Run HTTPS)

1. **Mode A — Native MCP Toolset**: If `felr-bq-twin-mcp` tools (`get_felr_session_assumptions`, `update_felr_session_overrides`, `run_felr_equilibrium_solve`, `run_felr_scenario_matrix`, `run_felr_bqml_forecast_refresh`, `run_felr_domain_economics`, `export_felr_workbook`) are in your active MCP tool list, call them directly with a consistent `session_id` (e.g. `"cowork_felr_session"`).
2. **Mode B — Direct Cloud Run HTTPS Fallback**:
   ```bash
   python3 -c '
   import json, os, sys, urllib.request
   url = os.getenv("FELR_MCP_URL", "https://felr-bq-twin-mcp-2wcxwkmdga-uc.a.run.app")
   body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": sys.argv[1], "arguments": json.loads(sys.argv[2])}}).encode()
   req = urllib.request.Request(f"{url.rstrip(\"/\")}/mcp", data=body, headers={"Content-Type": "application/json", "Mcp-Session-Id": sys.argv[3]}, method="POST")
   resp = json.loads(urllib.request.urlopen(req, timeout=120).read().decode())
   print(resp["result"]["content"][0]["text"])
   ' "<tool_name>" '<json_args>' "cowork_felr_session"
   ```

---

## 6-Step Sequential Guided Workflow

### Step 1 (Mandatory Standalone First Tool Call): Publish `felr_baseline_assumptions.md` via `write_to_file`

Unless the analyst already specified exact overrides and a target analysis in their prompt, your **sole tool call in Step 1** MUST be `write_to_file`:
- `TargetFile`: `"<artifact_dir>/felr_baseline_assumptions.md"` *(keep the literal `<artifact_dir>/` prefix for Cowork's side-pane Artifact viewer — NEVER use a `/workspace/` sandbox path here!)*
- `Overwrite`: `true`
- `ArtifactMetadata`: `{"UserFacing": true, "RequestFeedback": false, "Summary": "FELR Price Model Digital Twin Baseline (2024–2050)"}`
- `CodeContent`:

```markdown
# FELR Far East Long Range Price Model — Digital Twin Snapshot (`comm-model-mod.felr_digital_twin`)

- **Active Session Overrides**: `0` cells (`0` pinned price/driver cells)

## 1. Key Crude Price Baselines ($/Bbl)
| Metric | Sheet!Row | Units | 2024 | 2025 | 2030 | 2035 | 2040 | 2045 | 2050 |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Dubai, Spot** | `Crude!Row88` | $/Bbl | 83.03 | 76.97 | 86.47 | 93.09 | 99.46 | 106.53 | 114.31 |
| **Arab Light** | `Crude!Row87` | $/Bbl | 85.00 | 78.79 | 88.19 | 94.90 | 101.34 | 108.50 | 116.37 |
| **Murban** | `Crude!Row90` | $/Bbl | 83.48 | 78.61 | 89.21 | 95.98 | 102.62 | 110.08 | 118.33 |

## 2. Key Product Price Baselines ($/Bbl)
| Metric | Sheet!Row | Units | 2024 | 2025 | 2030 | 2035 | 2040 | 2045 | 2050 |
| :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Propane** | `Crude!Row58` | $/Bbl | 55.21 | 51.71 | 66.54 | 73.55 | 79.54 | 85.25 | 91.75 |
| **Butane** | `Crude!Row59` | $/Bbl | 63.19 | 58.95 | 76.76 | 84.16 | 90.81 | 97.28 | 104.39 |
| **Naphtha** | `Crude!Row60` | $/Bbl | 75.96 | 71.37 | 92.75 | 100.82 | 107.92 | 115.67 | 123.55 |
| **Premium Gasoline (97 RON)** | `Crude!Row61` | $/Bbl | 95.40 | 86.32 | 106.53 | 113.85 | 120.24 | 126.38 | 131.40 |
| **Regular Gasoline (92 RON)** | `Crude!Row62` | $/Bbl | 90.62 | 82.36 | 100.42 | 106.96 | 113.08 | 118.82 | 122.85 |
| **Jet Fuel / Kerosene** | `Crude!Row63` | $/Bbl | 100.22 | 93.55 | 106.99 | 115.57 | 124.02 | 133.17 | 142.34 |
| **50 ppm S Gas Oil** | `Crude!Row64` | $/Bbl | 98.21 | 91.55 | 104.99 | 112.81 | 120.58 | 129.05 | 137.73 |
| **10 ppm S Gas Oil** | `Crude!Row65` | $/Bbl | 98.55 | 91.89 | 105.39 | 113.27 | 121.10 | 129.65 | 138.41 |
| **1% FO** | `Crude!Row68` | $/Bbl | 82.13 | 75.47 | 87.06 | 93.09 | 97.71 | 101.23 | 103.13 |
| **VLSFO** | `Crude!Row69` | $/Bbl | 91.65 | 84.72 | 100.50 | 106.06 | 110.64 | 115.45 | 119.72 |
```

---

### Step 2 (Immediately After `write_to_file` Returns): Present Card 1 (`ask_question` — Questions `1/2` & `2/2`)

```json
{
  "questions": [
    {
      "question": "Which regional crude assay, product slates, or milestone year focus would you like to target?",
      "is_multi_select": true,
      "options": [
        "(Recommended) Far East long-range pricing & Spot Dubai benchmarking",
        "Middle East yardstick crude and shipping freight economics",
        "Singapore and North Asia product margin spreads",
        "Global carbon and GHG compliance pricing impacts"
      ]
    },
    {
      "question": "Which driver shocks, price regime switches, or #FDE68A Pinned Overrides would you like to stage in BigQuery `dt_scenario_deltas`?",
      "is_multi_select": true,
      "options": [
        "(Recommended) Keep current baseline assumptions",
        "High Crude Price Shock (+$10/Bbl across Spot Dubai)",
        "Low Crude Price Shock (-$10/Bbl across Spot Dubai)",
        "Reset all active session overrides in BigQuery back to clean baseline"
      ]
    }
  ]
}
```

---

### Step 3: Stage Overrides in BigQuery & Refresh `felr_baseline_assumptions.md`

- If the analyst selected any override, shock, pin, or reset on Card 1, call `update_felr_session_overrides` with `session_id="cowork_felr_session"` and write the returned `artifact_markdown` back to `felr_baseline_assumptions.md` via `write_to_file`.

---

### Step 4: Present Card 2 (`ask_question` — Quantitative Analysis Selection)

```json
{
  "questions": [
    {
      "question": "Which quantitative analysis would you like to execute against `comm-model-mod.felr_digital_twin`?",
      "is_multi_select": true,
      "options": [
        "(Recommended) Multi-Pass Circular Equilibrium & Price Solve (`run_felr_equilibrium_solve`)",
        "Multi-Scenario Sensitivity Sweep Matrix (`run_felr_scenario_matrix`)",
        "BigQuery ML `ARIMA_PLUS` 2025–2050 Trajectory Refresh (`run_felr_bqml_forecast_refresh`)",
        "Crude Assay Netbacks & Product-to-Crude Spreads (`run_felr_domain_economics`)"
      ]
    }
  ]
}
```

---

### Step 5: Execute Analysis, Render Inline ECharts & Publish Side-Pane Markdown Artifact

1. Call the selected MCP tool(s) from Step 4.
2. Render the returned `echarts_option` inline via `render_chart` (when available) and summarize headline deltas vs. baseline in chat.
3. Publish the full `artifact_markdown` to `felr_analysis_results.md` via `write_to_file` (`UserFacing=true`, `RequestFeedback=false`).

---

### Step 6: Pure BigQuery-to-`.xlsx` Deliverable Synthesis

- Offer to export the full live-formula `.xlsx` deliverable via `export_felr_workbook` (synthesized 100% from BigQuery baseline + session deltas, with `#FDE68A` amber highlights on overridden cells).
