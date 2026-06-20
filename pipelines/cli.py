"""CLI entry points for pipeline orchestration (foundation stubs only)."""

from __future__ import annotations

import argparse
import sys

from pipelines.config import get_settings
from pipelines.logging_config import configure_logging, get_logger


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vb-pipeline",
        description="Vegan Basket Analytics pipeline CLI (foundation stub).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate configuration without executing ingestion.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the pipeline CLI."""
    args = build_parser().parse_args(argv)
    settings = get_settings()
    configure_logging(log_level=settings.log_level, log_format=settings.log_format)
    logger = get_logger("pipelines.cli", app_env=settings.app_env)

    settings.ensure_directories()

    if args.dry_run:
        logger.info(
            "pipeline_dry_run",
            duckdb_path=str(settings.duckdb_path),
            dlt_pipeline=settings.dlt_pipeline_name,
            message="Configuration validated; ingestion not implemented yet.",
        )
        return 0

    logger.warning(
        "pipeline_not_implemented",
        message="Ingestion pipeline will be implemented in a later phase.",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
