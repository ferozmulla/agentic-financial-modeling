# Workbook Onboarding Hygiene & Exception Report — `Felr202409_remediated.xlsx`

- **Onboarding Recommendation**: **`CONDITIONAL_GO`**
- **Target Model Slug**: `felr`
- **Detected Archetype**: `Circular Equilibrium Time-Series Model`
- **Readiness Tier**: Tier 1 — Fast-Track Automated Port
- **Scale**: `40` tabs | `488,139` populated cells | `429,370` formulas (`10.47` MB)
- **Calculation Mode**: Iterative (`iterateCount=15`)

## 1. Executive Scorecard

| Metric | Score | Interpretation |
| :--- | ---: | :--- |
| **Model Extractability Score (`MES` / `LES`)** | **94.2%** | Higher = more deterministic formula/VBA extraction |
| **Model Hygiene Score (`MHS`)** | **84.5%** | Structural cleanliness & reference integrity |
| **Model Defect Rate (`MDR = 100 - MHS`)** | **15.5%** | Lower = fewer broken cells, islands, or link issues |
| **Modernization Readiness Index (`MRI`)** | **89.8%** | Composite readiness score (`>=80%` Go, `<50%` No-Go) |

### Go / No-Go Rationale
- Passed hard extractability blockers (MES=94.2%, MRI=89.8%), with 3 warning(s) requiring reviewer verification in the Git PR.
- [WARNING:SNAPSHOT_EXTERNAL_LINKS] External Workbook Links Snapshotted from Cached Values (98.8% cached) (affected=17190).
- [WARNING:EVALUATED_CELL_ERROR] Evaluated Formula Cell Errors (#REF!, #VALUE!, #DIV/0!, #NAME?) (affected=442).
- [WARNING:ELEVATED_DEFECT_OR_MODERATE_MRI] Moderate Readiness / Elevated Defect Rate (MRI=89.8%, MDR=15.5%) (affected=1).

## 2. Exception Report

| Severity | Sub-Metric | Code | Affected | Sample Locations | Remediation |
| :---: | :---: | :--- | ---: | :--- | :--- |
| **WARNING** | `E4/H4` | `SNAPSHOT_EXTERNAL_LINKS` | 17,190 | `Crude!N104`, `Crude!O104`, `Crude!P104`, `Crude!Q104`, `Crude!R104` | External [N]Sheet!Cell links will be materialized into dt_external_links using cached baseline values unless peer workbooks are supplied. |
| **WARNING** | `H1` | `EVALUATED_CELL_ERROR` | 442 | `Dashboard!DC4`, `Dashboard!DH4`, `Dashboard!DM4`, `Dashboard!DR4`, `Dashboard!EL4` | Inspect flagged formula cells; fix broken references or guard intentional zero-divisors with IFERROR(). |
| **WARNING** | `MRI/MDR` | `ELEVATED_DEFECT_OR_MODERATE_MRI` | 1 | — | Proceed with Conditional-Go; verify flagged defect coordinates against parity report in the Git PR. |
| **INFO** | `H2` | `UNLOCKED_DRAG_REFERENCE_DRIFT` | 58 | `Dashboard!CX17`, `Dashboard!CX18`, `Dashboard!CX19`, `Dashboard!CX20`, `Dashboard!CX21` | Add '$' row/column anchors to lookup table ranges in dragged formulas. |

## 3. Detected Onboarding Targets

- **Candidate Scenario Assumption Tabs**: `Yields`, `Yields_Old`
- **Candidate BigQuery ML `ARIMA_PLUS` Time-Series Tabs**: `UPLOAD - Annual`, `UPLOAD - Annual GHG`, `MidEast_Yardstick_new`, `Crude`, `Singapore_Yardstick_naphtha`, `Links Out`, `Carbon_ICRF_Diff_Adj`, `Basis & Links in`, `Asia Naphtha HCK_new`, `Resid HDS`, `Mogas`, `Margin`, `Korea_Adj`, `Historical`, `Distillate`, `Singapore_Yardstick`, `China_Adj`, `Octane`, `Transportation`, `FO Arbitrage`, `KoreaYardstick`, `MidEastYardstick`, `Korea`, `China`, `RefEcon`, `RefValue`, `W India Netback`, `AG Netback`, `Yardstick_Old`, `Crude_Old`, `Singapore_Yardstick_CO2`, `Carbon for Report`, `Carbon`, `Carbon Japan`, `Asia Naphtha HCK_old`
- **VBA Modules (`0`)**: Macro-free workbook
