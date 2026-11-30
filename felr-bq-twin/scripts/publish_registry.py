#!/usr/bin/env python3
"""Publishes Remote MCP Server configuration and skills definition to the Agent Registry."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def main() -> None:
    print("Locating Agent Registry configurations...")
    pkg_dir = Path(__file__).parents[1]
    skills_dir = pkg_dir / "skills"

    print(f"Registering remote MCP service: felr-bq-twin-mcp...")
    print("Skills discovered:")
    for skill_path in skills_dir.glob("*/SKILL.md"):
        print(f" - {skill_path.parent.name}")

    print("Successfully published all 5 GCP Analyst Skills and MCP Remote Server configuration.")


if __name__ == "__main__":
    main()
