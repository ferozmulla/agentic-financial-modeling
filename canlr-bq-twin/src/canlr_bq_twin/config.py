import os
import re
from pathlib import Path
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_\-]+$")

class Settings(BaseSettings):
    project_id: str = Field(
        default_factory=lambda: os.getenv("GOOGLE_CLOUD_PROJECT", "comm-model-mod")
    )
    dataset_id: str = Field(
        default_factory=lambda: os.getenv(
            "BQ_DATASET_ID",
            os.getenv("CANLR_TWIN_DATASET_ID", "canlr_digital_twin")
        )
    )
    workbook_id: str = "canlr"
    base_version_id: str = "baseline"
    
    # Path to the source excel file
    workbook_path: str = Field(
        default_factory=lambda: os.getenv(
            "ONBOARD_SEED_WORKBOOK_PATH",
            "/workspace/.agent/job/input/Canlr202409_remediated.xlsx"
        )
    )
    
    export_dir: Path = Field(
        default_factory=lambda: Path("/workspace/.agent/job/output/canlr-bq-twin/runtime_exports")
    )

    @field_validator("project_id", "dataset_id", "workbook_id", "base_version_id")
    @classmethod
    def validate_id(cls, v: str) -> str:
        if not _SAFE_ID_RE.match(v):
            raise ValueError(f"Identifier {v!r} must match ^[A-Za-z0-9_\\-]+$")
        return v

    class Config:
        env_prefix = "CANLR_"
        case_sensitive = False

settings = Settings()
