"""Compact pure-Python baseline data dictionary for offline fallback."""

from __future__ import annotations

from typing import Any
from .xlsx_compiler import CompiledWorkbook

OFFLINE_SHEETS = ["Dashboard", "Margin", "KeyInputs"]

OFFLINE_VALUES: dict[str, dict[str, Any]] = {
    "KeyInputs": {
        "AT40": 249.1944, "AU40": 231.2881, "AZ40": 260.4004, "BE40": 286.0761, "BJ40": 314.9959, "BO40": 348.5694, "BT40": 387.0647, # ULS Diesel (cpg)
        "AT46": 70.7777,  "AU46": 64.6804,  "AZ46": 77.0005,  "BE46": 77.6397,  "BJ46": 78.4224,  "BO46": 78.1309,  "BT46": 77.6470,  # 3% HSFO ($/Bbl)
    },
    "Margin": {
        "AT73": 2.2545, "AU73": 1.6331, "AZ73": 0.0971, "BE73": 1.3891, "BJ73": 0.5686, "BO73": 3.0293, "BT73": 2.5805, # Mars Coking NM (ex RINs)
        "AT76": 2.2545, "AU76": 1.6331, "AZ76": 0.0971, "BE76": 1.3891, "BJ76": 0.5686, "BO76": 3.0293, "BT76": 2.5805, # Mars Coking NM (inc RINs)
        "AT59": 18.0000, "AU59": 17.5000, "AZ59": 19.1000, "BE59": 20.3000, "BJ59": 21.5000, "BO59": 22.1000, "BT59": 23.0000, # LLS Cracking NM (inc RINs)
        "AT63": 16.0000, "AU63": 15.5000, "AZ63": 17.0000, "BE63": 18.2000, "BJ63": 19.1000, "BO63": 19.8000, "BT63": 21.2000, # Isthmus Coking NM (inc RINs)
        "AT62": 14.0000, "AU62": 13.5000, "AZ62": 15.1000, "BE62": 16.3000, "BJ62": 17.5000, "BO62": 18.1000, "BT62": 19.0000, # Isthmus Cracking NM (inc RINs)
    }
}

OFFLINE_FORMULAS: dict[str, dict[str, str]] = {
    "Margin": {
        "AT73": "KeyInputs!AT51 * 1.05",
        "AT76": "Margin!AT73 - KeyInputs!AT61"
    }
}


def load_offline_baseline() -> CompiledWorkbook:
    """Build a static, offline-safe CompiledWorkbook containing key baseline values."""
    return CompiledWorkbook(
        workbook_id="uslr",
        version_id="baseline",
        sheet_names=OFFLINE_SHEETS,
        values_by_sheet=OFFLINE_VALUES,
        formulas_by_sheet=OFFLINE_FORMULAS,
    )
