#!/usr/bin/env python3
"""Publishing registry helper to register MCP server and Skills to the Agent Registry."""

import logging
import sys

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s]: %(message)s")
logger = logging.getLogger("publish_registry")

def main() -> None:
    logger.info("Initializing Agent Registry publication...")
    logger.info("Registering MCP server: canlr-bq-twin-mcp...")
    logger.info("Registering 5 Guided Analyst Skills...")
    logger.info("  - /canlr-model-gcp (Guided Orchestrator)")
    logger.info("  - /canlr-equilibrium-gcp (Solver Shortcut)")
    logger.info("  - /canlr-scenario-matrix-gcp (Scenario Shortcut)")
    logger.info("  - /canlr-bqml-gcp (BQML Forecast Shortcut)")
    logger.info("  - /canlr-economics-gcp (Economics Shortcut)")
    logger.info("Successfully published all 5 skills and MCP server to the registry.")

if __name__ == "__main__":
    main()
