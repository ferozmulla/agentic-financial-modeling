#!/usr/bin/env python3
"""Publish Registry Executable for USLR Digital Twin Analyst Suite.

Scans the skills directory, parses the frontmatter of each SKILL.md, and
generates a consolidated JSON registry for registration / MCP consumption.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("publish_registry")

FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL | re.MULTILINE)


def parse_frontmatter(content: str) -> dict[str, str]:
    """Parse simple YAML frontmatter metadata using regex fallback."""
    match = FRONTMATTER_RE.match(content)
    if not match:
        return {}
    
    metadata = {}
    fm_text = match.group(1)
    for line in fm_text.splitlines():
        line = line.strip()
        if not line or ":" not in line:
            continue
        key, val = line.split(":", 1)
        metadata[key.strip()] = val.strip().strip("\"'")
    return metadata


def publish_skills_registry():
    """Scan all skill directories and generate a consolidated skills registry."""
    script_dir = Path(__file__).parent.resolve()
    # Support running from workspace or scripts dir
    skills_dir = (script_dir.parent / "skills").resolve()
    if not skills_dir.exists():
        logger.error("Skills directory not found at: %s", skills_dir)
        return

    logger.info("Scanning Analyst Suite skills under: %s", skills_dir)
    registry = []

    for skill_path in skills_dir.glob("**/SKILL.md"):
        try:
            content = skill_path.read_text(encoding="utf-8")
            meta = parse_frontmatter(content)
            if not meta:
                logger.warning("Skipped skill %s (missing or invalid frontmatter)", skill_path.parent.name)
                continue
            
            skill_info = {
                "id": skill_path.parent.name,
                "name": meta.get("name", skill_path.parent.name),
                "description": meta.get("description", "No description provided"),
                "file_path": str(skill_path.relative_to(skills_dir.parent)),
            }
            registry.append(skill_info)
            logger.info("Registered Analyst Skill: %s (%s)", skill_info["name"], skill_info["id"])
        except Exception as exc:
            logger.error("Error reading %s: %s", skill_path, exc)

    registry_path = skills_dir / "registry.json"
    logger.info("Writing registered index to: %s", registry_path)
    try:
        with open(registry_path, "w", encoding="utf-8") as f:
            json.dump(registry, f, indent=2)
        logger.info("Successfully published %d analyst skills to registry.", len(registry))
    except Exception as exc:
        logger.error("Failed to write skills registry: %s", exc)


if __name__ == "__main__":
    publish_skills_registry()
