"""Runtime configuration via Pydantic BaseSettings."""

from __future__ import annotations

import os
import re
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_\-]+$")


class DigitalTwinSettings(BaseSettings):
    """Configuration settings for the USLR Digital Twin model."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    project_id: str = Field(
        default_factory=lambda: os.getenv("GOOGLE_CLOUD_PROJECT", "comm-model-mod")
    )
    dataset_id: str = Field(
        default_factory=lambda: os.getenv(
            "BQ_DATASET_ID",
            os.getenv("USLR_TWIN_DATASET_ID", "uslr_digital_twin")
        )
    )
    workbook_id: str = "uslr"
    base_version_id: str = "baseline"

    @field_validator("project_id", "dataset_id", "workbook_id", "base_version_id")
    @classmethod
    def validate_identifiers(cls, val: str) -> str:
        """Enforce strict safe BigQuery identifier patterns."""
        cleaned = val.strip()
        if not _SAFE_ID_RE.match(cleaned):
            raise ValueError(f"Unsafe BigQuery / Digital Twin identifier: {val!r}")
        return cleaned


settings = DigitalTwinSettings()
