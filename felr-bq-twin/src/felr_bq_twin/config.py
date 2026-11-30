import re
from pathlib import Path
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_\-]+$")


class Settings(BaseSettings):
    project_id: str = Field(default="gcp-project-placeholder")
    dataset_id: str = Field(default="comm_model_mod")
    workbook_id: str = Field(default="felr")
    base_version_id: str = Field(default="baseline")
    export_dir: Path = Field(default=Path("/tmp/runtime_exports"))

    @field_validator("project_id", "dataset_id", "workbook_id", "base_version_id")
    @classmethod
    def validate_identifier(cls, val: str) -> str:
        if not _SAFE_ID_RE.match(val):
            raise ValueError(f"Unsafe identifier found: {val}")
        return val

    class Config:
        env_prefix = "FELR_TWIN_"
        env_file = ".env"
        extra = "ignore"


settings = Settings()
