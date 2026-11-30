# Workbook Onboarding Hygiene & Exception Report — `Canlr202409_remediated.xlsx`

- **Onboarding Recommendation**: **`CONDITIONAL_GO`**
- **Target Model Slug**: `canlr`
- **Detected Archetype**: `Circular Equilibrium Time-Series Model`
- **Readiness Tier**: Tier 1 — Fast-Track Automated Port
- **Scale**: `40` tabs | `407,377` populated cells | `346,590` formulas (`8.50` MB)
- **Calculation Mode**: Iterative (`iterateCount=1`)

## 1. Executive Scorecard

| Metric | Score | Interpretation |
| :--- | ---: | :--- |
| **Model Extractability Score (`MES` / `LES`)** | **92.7%** | Higher = more deterministic formula/VBA extraction |
| **Model Hygiene Score (`MHS`)** | **81.7%** | Structural cleanliness & reference integrity |
| **Model Defect Rate (`MDR = 100 - MHS`)** | **18.3%** | Lower = fewer broken cells, islands, or link issues |
| **Modernization Readiness Index (`MRI`)** | **87.8%** | Composite readiness score (`>=80%` Go, `<50%` No-Go) |

### Go / No-Go Rationale
- Passed hard extractability blockers (MES=92.7%, MRI=87.8%), with 3 warning(s) requiring reviewer verification in the Git PR.
- [WARNING:SNAPSHOT_EXTERNAL_LINKS] External Workbook Links Snapshotted from Cached Values (100.0% cached) (affected=51373).
- [WARNING:EVALUATED_CELL_ERROR] Evaluated Formula Cell Errors (#REF!, #VALUE!, #DIV/0!, #NAME?) (affected=401).
- [WARNING:ELEVATED_DEFECT_OR_MODERATE_MRI] Moderate Readiness / Elevated Defect Rate (MRI=87.8%, MDR=18.3%) (affected=1).

## 2. Exception Report

| Severity | Sub-Metric | Code | Affected | Sample Locations | Remediation |
| :---: | :---: | :--- | ---: | :--- | :--- |
| **WARNING** | `E4/H4` | `SNAPSHOT_EXTERNAL_LINKS` | 51,373 | `Links In!B8`, `Links In!C8`, `Links In!D8`, `Links In!E8`, `Links In!F8` | External [N]Sheet!Cell links will be materialized into dt_external_links using cached baseline values unless peer workbooks are supplied. |
| **WARNING** | `H1` | `EVALUATED_CELL_ERROR` | 401 | `Links In!E84`, `Links In!E85`, `Links In!E86`, `Links In!N88`, `Links In!O88` | Inspect flagged formula cells; fix broken references or guard intentional zero-divisors with IFERROR(). |
| **WARNING** | `MRI/MDR` | `ELEVATED_DEFECT_OR_MODERATE_MRI` | 1 | — | Proceed with Conditional-Go; verify flagged defect coordinates against parity report in the Git PR. |
| **INFO** | `H2` | `UNLOCKED_DRAG_REFERENCE_DRIFT` | 99 | `Links In!I209`, `Links In!J209`, `Links In!K209`, `Links In!L209`, `Links In!M209` | Add '$' row/column anchors to lookup table ranges in dragged formulas. |

## 3. Detected Onboarding Targets

- **Candidate Scenario Assumption Tabs**: `Worldscale`, `Pipeline`
- **Candidate BigQuery ML `ARIMA_PLUS` Time-Series Tabs**: `Links In`, `Links Out`, `UPLOAD - Annual`, `NetbackAnalysis`, `Worldscale`, `Tanker Rates`, `Tariffs`, `Condensate`, `Chicago`, `Chicago Full Cost Margins`, `Wood River`, `Cushing`, `USGC`, `Field Netback`, `Chicago Refining`, `USGC Refining`, `Chicago Return`, `Product Pricing`, `Diffs_for_Visuals`, `Group3 Refining`, `Philadelphia Refining`, `Puget Sound_LA`, `Philadelphia`, `Puget Sound_LA Refining`, `VGO`, `Montreal`, `Sarnia`, `Vancouver`, `Quebec`, `Saint John, NB`, `Japan`
- **VBA Modules (`0`)**: Macro-free workbook
