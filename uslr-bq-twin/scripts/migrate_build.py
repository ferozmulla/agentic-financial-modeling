#!/usr/bin/env python3
"""Migration script to copy clean production package files to GCSFuse mount.

Excludes pycache, pytest caches, build artifacts, and test suites.
"""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("migrate_build")

EXCLUDED_PATTERNS = {
    ".pytest_cache",
    "__pycache__",
    ".egg-info",
    "runtime_exports",
    ".git",
}


def should_exclude(path: Path) -> bool:
    """Check if the given path matches any of the excluded patterns."""
    for part in path.parts:
        for pattern in EXCLUDED_PATTERNS:
            if pattern in part:
                return True
    return False


def copy_file_bytes(src: Path, dst: Path):
    """Copy file safely by reading and writing raw bytes."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(src.read_bytes())


def migrate():
    src_root = Path("/workspace/uslr-bq-twin").resolve()
    dst_root = Path("/workspace/.agent/job/output/uslr-bq-twin").resolve()

    logger.info("Migrating package files from %s to %s", src_root, dst_root)

    # 1. Copy key top-level files
    top_level_files = [
        "Dockerfile",
        "requirements.txt",
        "pyproject.toml",
        "README.md",
    ]
    for filename in top_level_files:
        src_file = src_root / filename
        if src_file.is_file():
            dst_file = dst_root / filename
            logger.info("Copying file: %s", filename)
            copy_file_bytes(src_file, dst_file)

    # 2. Copy directories: src, skills, scripts
    directories_to_copy = ["src", "skills", "scripts", "tests"]
    for dir_name in directories_to_copy:
        src_dir = src_root / dir_name
        if not src_dir.is_dir():
            continue
        logger.info("Copying directory: %s", dir_name)
        for item in src_dir.rglob("*"):
            if item.is_file() and not should_exclude(item):
                rel_path = item.relative_to(src_root)
                dst_file = dst_root / rel_path
                copy_file_bytes(item, dst_file)

    logger.info("Migration complete!")


if __name__ == "__main__":
    migrate()
