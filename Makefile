# Makefile for melbourne-pedestrian-dbt
#
# Usage:
#   make setup          create venv and install dependencies
#   make download       fetch real data from City of Melbourne (replaces synthetic seeds)
#   make build          run the full dbt pipeline: deps -> seed -> run -> test
#   make docs           generate + serve dbt documentation locally
#   make clean          remove dbt artifacts and the DuckDB warehouse
#   make fresh          clean + rebuild from scratch

# Tell dbt to look for profiles.yml in this directory, not ~/.dbt/
export DBT_PROFILES_DIR=.

PYTHON      ?= python3
VENV        := .venv
VENV_BIN    := $(VENV)/bin
PIP         := $(VENV_BIN)/pip
DBT         := $(VENV_BIN)/dbt

.PHONY: setup download build deps seed run test docs clean fresh

setup:
	@echo "Creating virtual environment..."
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@echo ""
	@echo "Setup complete. Activate the venv with:"
	@echo "    source $(VENV_BIN)/activate"
	@echo ""
	@echo "Then run 'make build' to compile and run the project."

download:
	@echo "Downloading real City of Melbourne pedestrian data..."
	@echo "This replaces the synthetic seeds. Takes 2-5 minutes."
	$(VENV_BIN)/python ingest/download_data.py --sample

# Each step depends on the one before it so that running any step runs the
# whole prerequisite chain. Seeds must exist before models can reference
# them as sources, hence the explicit seed -> run -> test ordering.
deps:
	$(DBT) deps

seed: deps
	$(DBT) seed

run: seed
	$(DBT) run

test: run
	$(DBT) test

# 'build' is the full pipeline. We don't use 'dbt build' here because it
# parallelises seeds and models in a single graph, which can race when
# sources point at seed-loaded tables. Sequential is reliable.
build: test

docs: build
	$(DBT) docs generate
	@echo ""
	@echo "Documentation generated. Starting docs server on http://localhost:8080"
	@echo "Press Ctrl+C to stop."
	$(DBT) docs serve

clean:
	rm -rf target/ dbt_packages/ logs/
	rm -f warehouse.duckdb warehouse.duckdb.wal

fresh: clean build
