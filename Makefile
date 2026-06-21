SHELL := /bin/bash
.DEFAULT_GOAL := help

PYTHON ?= $(shell command -v python3.12 2>/dev/null || command -v python3 2>/dev/null)
VENV ?= .venv

ifeq ($(wildcard $(VENV)/bin/python),)
  PY := $(PYTHON)
else
  PY := $(VENV)/bin/python
endif

PIP := $(PY) -m pip
RUFF := $(PY) -m ruff
PYTEST := $(PY) -m pytest
DBT := $(PY) -m dbt.cli.main
PRE_COMMIT := $(if $(wildcard $(VENV)/bin/pre-commit),$(VENV)/bin/pre-commit,pre-commit)

export PYTHONPATH := .
export DUCKDB_PATH ?= ./data/warehouse.duckdb
export DBT_PROFILES_DIR ?= ./dbt

.PHONY: help setup lint test pipeline dbt-run dashboard docker-up docker-down clean

help: ## Show available targets
	@grep -E '^[a-zA-Z0-9_-]+:.*##' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

setup: ## Install dependencies, copy env templates, and install pre-commit hooks
	@test -n "$(PYTHON)" || (echo "Python 3.12+ is required but was not found in PATH" && exit 1)
	@$(PYTHON) -c 'import sys; assert sys.version_info >= (3, 12), f"Python 3.12+ required, found {sys.version}"'
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e ".[dev]"
	@test -f .env || cp .env.example .env
	@test -f dbt/profiles.yml || cp dbt/profiles.yml.example dbt/profiles.yml
	mkdir -p data credentials
	$(PRE_COMMIT) install
	@echo "Setup complete. Activate the virtualenv with: source $(VENV)/bin/activate"

lint: ## Run Ruff linter and formatter checks
	$(RUFF) check pipelines tests scripts
	$(RUFF) format --check pipelines tests scripts

test: ## Run pytest suite (unit tests only)
	$(PYTEST)

test-integration: ## Run integration tests (requires Google credentials)
	$(PYTEST) -m integration

pipeline: ## Run ingestion pipeline
	$(PY) -m pipelines.cli

dbt-run: ## Run dbt models against DuckDB
	$(DBT) seed --project-dir dbt --profiles-dir dbt
	$(DBT) run --project-dir dbt --profiles-dir dbt

dashboard: ## Print Rill dashboard startup instructions
	@echo "Rill semantic models are in ./rill/models and ./rill/metrics"
	@echo "Build marts first: make dbt-run"
	@echo "Project directory: ./rill"
	@echo "Install Rill CLI: https://docs.rilldata.com/install"
	@echo "Then run: cd rill && rill start"

docker-up: ## Start Docker Compose services
	docker compose up -d --build

docker-down: ## Stop Docker Compose services
	docker compose down

clean: ## Remove virtualenv, caches, and build artifacts
	rm -rf $(VENV) .pytest_cache .ruff_cache dbt/target dbt/dbt_packages
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
