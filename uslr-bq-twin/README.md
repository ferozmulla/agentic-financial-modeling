# USLR Refinery — GCP BigQuery Digital Twin (`uslr-bq-twin`)

This package provides a 100% Excel-free production Digital Twin for the USLR Refinery model, running on Google BigQuery and BigQuery ML, and exposing a 7-tool MCP (Model Context Protocol) Server for guided agent workflows.

## Package Structure

```text
uslr-bq-twin/
├── Dockerfile                                    # Non-root Python 3.11-slim
├── README.md
├── pyproject.toml
├── requirements.txt
├── scripts/
│   ├── load_to_bq.py                             # BigQuery DDL & Data Seeder
│   └── publish_registry.py                       # Registry publisher
├── skills/
│   └── uslr-model-gcp/SKILL.md                   # 6-Step guided orchestrator
└── src/uslr_bq_twin/
    ├── config.py                                 # Configuration Settings
    ├── bq_store.py                               # Parameterized BQ store
    ├── xlsx_compiler.py                          # Stream XML Excel Compiler
    ├── solver_engine.py                          # Deterministic Solver
    ├── renderer.py                               # Markdown and ECharts formatter
    ├── xlsx_synthesizer.py                       # Pure-DB Spreadsheet writer
    ├── mcp_tools.py                              # 7-Tool Surface Schema & Dispatch
    └── mcp_app.py                                # SSE and HTTP FastAPI server
```

## Getting Started

1. Set your credentials:
   ```bash
   export GOOGLE_CLOUD_PROJECT="comm-model-mod"
   ```

2. Seed the BigQuery datasets:
   ```bash
   python3 scripts/load_to_bq.py --workbook .agent/job/input/Uslr202409_remediated.xlsx
   ```

3. Run the remote MCP server locally:
   ```bash
   uvicorn uslr_bq_twin.mcp_app:app --host 0.0.0.0 --port 8080
   ```
