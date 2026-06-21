# Vegan Basket Analytics

Technical foundation for the Vegan Basket analytics platform: Google Sheets ingestion (dlt), SQL transformations (dbt), DuckDB warehouse, and Rill dashboards.

> **Status:** Foundation phase — tooling and project structure only. Business-rule documentation conflicts are resolved; ETL implementation is next.

## Documentation

Business rules and data contracts live in `docs/`:

| Document | Purpose |
|---|---|
| [business_rules.md](docs/business_rules.md) | Transaction classification, rates, AR/AP |
| [data_dictionary.md](docs/data_dictionary.md) | Source and target schemas |
| [metric_definitions.md](docs/metric_definitions.md) | KPI formulas and grains |
| [data_quality_rules.md](docs/data_quality_rules.md) | DQ rule catalog |
| [source_to_target_mapping.md](docs/source_to_target_mapping.md) | Pipeline lineage |
| [architecture_decisions.md](docs/architecture_decisions.md) | ADRs and stack choices |
| [local_development.md](docs/local_development.md) | Local dev workflow |
| [google_sheets_setup.md](docs/google_sheets_setup.md) | Service account and sheet sharing |
| [environment_variables.md](docs/environment_variables.md) | Configuration reference |
| [deletion_and_retention.md](docs/deletion_and_retention.md) | Row deletion detection and soft-delete strategy |

## Resolved Business Rules (2026-06-21)

| Topic | Decision |
|---|---|
| Rate historization | Staging tables hold rate history; point-in-time lookup at transform (ADR-005); no SCD Type 2 rate dimensions |
| Duplicate submissions | Flag `warning`; load both rows |
| Missing payment mode | Default to `Cash` in staging; DQ `warning` |
| Negative payments | Allowed as refunds/adjustments; DQ `warning` |
| Both vendor + customer | Invalid input; DQ `warning`; load using `transaction_type` |
| Source row deletion | Snapshot diff per load; soft-delete in warehouse; reactivation if row returns |
| KPI targets | Provisional thresholds in `metric_definitions.md` §15 (client review pending) |

## Technology Stack

| Component | Tool |
|---|---|
| Language | Python 3.12 |
| Warehouse | DuckDB |
| Ingestion | dlt |
| Transform | dbt-core + dbt-duckdb |
| Dashboards | Rill |
| Containers | Docker Compose |
| CI | GitHub Actions |
| Linting | Ruff |
| Testing | Pytest |
| Hooks | pre-commit |
| Logging | structlog (structured JSON or console) |

## Repository Structure

```
├── pipelines/          # Python ingestion & orchestration
├── dbt/                # dbt project (models, seeds, tests)
├── rill/               # Rill dashboard project
├── tests/              # Pytest suite
├── docs/               # Business & technical documentation
├── scripts/            # Setup and utility scripts
├── data/               # Local DuckDB and raw files (gitignored)
├── .github/workflows/  # CI pipelines
├── docker-compose.yml
├── pyproject.toml
├── Makefile
└── README.md
```

## Quick Start

### Prerequisites

- Python 3.12
- Docker and Docker Compose (optional but recommended)
- Make

### Setup

```bash
make setup
source .venv/bin/activate
```

Configure Google Sheets credentials when ready for ingestion (not required for foundation tests). See [docs/google_sheets_setup.md](docs/google_sheets_setup.md).

### Verify

```bash
make lint
make test
make pipeline    # dry-run — validates config
make dbt-run     # runs foundation placeholder model
```

### Docker

```bash
cp .env.example .env
docker compose up -d --build
docker compose exec analytics make test
```

## Makefile Targets

| Target | Description |
|---|---|
| `make setup` | Create venv, install deps, copy env templates, install pre-commit |
| `make lint` | Run Ruff check and format verification |
| `make test` | Run Pytest |
| `make pipeline` | Run ingestion CLI (dry-run until implemented) |
| `make dbt-run` | Execute dbt models |
| `make dashboard` | Rill startup instructions |

## Next Phase

1. Implement Google Sheets extraction via dlt
2. Build dbt staging → intermediate → fact/mart models per `docs/`
3. Implement DQ engine (rules above) and quarantine flow
4. Wire Rill to mart tables

## License

Proprietary — Vegan Basket internal use.
