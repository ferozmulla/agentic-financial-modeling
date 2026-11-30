# Canlr BigQuery Digital Twin (`canlr-bq-twin`)

This is the production BigQuery Digital Twin package for the `Canlr` Circular Equilibrium Time-Series Model.

## Package Layout

- `src/canlr_bq_twin/`: Main Python package containing:
  - `xlsx_compiler.py`: Fast streaming XML-based `.xlsx` compiler.
  - `solver_engine.py`: Deterministic circular solver and sensitivity matrix.
  - `renderer.py`: ECharts and Markdown table rendering.
  - `xlsx_synthesizer.py`: pure-DB `.xlsx` export.
  - `mcp_tools.py` & `mcp_app.py`: FastAPI server implementing full-duplex SSE and HTTP.
- `scripts/`: Loading and registry deployment utilities.
- `skills/`: Five guided analyst shortcut skills.
- `tests/`: Parity verification tests.

## Local Development & Testing

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run parity tests:
   ```bash
   ONBOARD_SEED_WORKBOOK_PATH="/workspace/.agent/job/input/Canlr202409_remediated.xlsx" python3 -m pytest tests/ -v
   ```
