# Workbook Onboarding Hygiene & Exception Report — `Uslr202409_remediated.xlsx`

- **Onboarding Recommendation**: **`CONDITIONAL_GO`**
- **Target Model Slug**: `uslr`
- **Detected Archetype**: `Standard Acyclic Time-Series Model`
- **Readiness Tier**: Tier 1 — Fast-Track Automated Port
- **Scale**: `44` tabs | `446,698` populated cells | `371,634` formulas (`10.88` MB)
- **Calculation Mode**: Standard Acyclic DAG

## 1. Executive Scorecard

| Metric | Score | Interpretation |
| :--- | ---: | :--- |
| **Model Extractability Score (`MES` / `LES`)** | **93.9%** | Higher = more deterministic formula/VBA extraction |
| **Model Hygiene Score (`MHS`)** | **79.6%** | Structural cleanliness & reference integrity |
| **Model Defect Rate (`MDR = 100 - MHS`)** | **20.4%** | Lower = fewer broken cells, islands, or link issues |
| **Modernization Readiness Index (`MRI`)** | **87.5%** | Composite readiness score (`>=80%` Go, `<50%` No-Go) |

### Go / No-Go Rationale
- Passed hard extractability blockers (MES=93.9%, MRI=87.5%), with 4 warning(s) requiring reviewer verification in the Git PR.
- [WARNING:SNAPSHOT_EXTERNAL_LINKS] External Workbook Links Snapshotted from Cached Values (98.5% cached) (affected=11464).
- [WARNING:EVALUATED_CELL_ERROR] Evaluated Formula Cell Errors (#REF!, #VALUE!, #DIV/0!, #NAME?) (affected=303).
- [WARNING:HARDCODED_ISLAND_IN_FORMULA_RUN] Hardcoded Numeric Islands Interrupting Time-Series Formula Runs (affected=9).
- [WARNING:ELEVATED_DEFECT_OR_MODERATE_MRI] Moderate Readiness / Elevated Defect Rate (MRI=87.5%, MDR=20.4%) (affected=1).

## 2. Exception Report

| Severity | Sub-Metric | Code | Affected | Sample Locations | Remediation |
| :---: | :---: | :--- | ---: | :--- | :--- |
| **WARNING** | `E4/H4` | `SNAPSHOT_EXTERNAL_LINKS` | 11,464 | `Historical_LinksIn!AI13`, `Historical_LinksIn!AJ13`, `Historical_LinksIn!AK13`, `Historical_LinksIn!AL13`, `Historical_LinksIn!AM13` | External [N]Sheet!Cell links will be materialized into dt_external_links using cached baseline values unless peer workbooks are supplied. |
| **WARNING** | `H1` | `EVALUATED_CELL_ERROR` | 303 | `Historical_LinksIn!AQ82`, `Historical_LinksIn!V92`, `Historical_LinksIn!W92`, `Historical_LinksIn!X92`, `Historical_LinksIn!Y92` | Inspect flagged formula cells; fix broken references or guard intentional zero-divisors with IFERROR(). |
| **WARNING** | `H2` | `HARDCODED_ISLAND_IN_FORMULA_RUN` | 9 | `Historical_LinksIn!Z46`, `Historical_LinksIn!AD46`, `Historical_LinksIn!AB105`, `Historical_LinksIn!AK262`, `Historical_LinksIn!AK264` | Confirm whether static overrides inside R1C1 series are intentional historical actuals or accidental paste-values. |
| **WARNING** | `MRI/MDR` | `ELEVATED_DEFECT_OR_MODERATE_MRI` | 1 | — | Proceed with Conditional-Go; verify flagged defect coordinates against parity report in the Git PR. |
| **INFO** | `H2` | `UNLOCKED_DRAG_REFERENCE_DRIFT` | 188 | `Links Out!H94`, `Links Out!H95`, `Links Out!L99`, `Links Out!M99`, `Links Out!N99` | Add '$' row/column anchors to lookup table ranges in dragged formulas. |

## 3. Detected Onboarding Targets

- **Candidate Scenario Assumption Tabs**: `Historical_LinksIn`, `Historical`, `CrudeYield05`, `KeyInputs`, `NewMayaYield`, `MarsYield`, `NewLLSYield`, `NewUSECYield`, `Yardsticks2022`, `NewIsthmusYield`, `CrudeYield04`, `ProductDiffYields`, `VGO Yield`, `Yld_old`
- **Candidate BigQuery ML `ARIMA_PLUS` Time-Series Tabs**: `UPLOAD - Annual`, `Historical_LinksIn`, `Links Out`, `Historical`, `Basis`, `Crude`, `KeyInputs`, `Links In`, `Octane`, `Dashboard`, `Margin`, `New York`, `Product Diffs`, `VGO`, `US Naphtha HCK_new`, `New Spec Products`, `Yardstick`, `Carbon`, `Yardstick_C02Aftertax`, `USEC_Yardstick Rev`, `USEC_Yardstick`, `Ref_IRR`, `Caribbean`, `CCLP`, `Table_XII_3`, `Yardstick_RIN`, `YS_old`, `Cushing`, `LLS-USEC Basis`, `Slide_Data`
- **VBA Modules (`0`)**: Macro-free workbook
