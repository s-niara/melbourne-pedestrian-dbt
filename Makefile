# Makefile for melbourne-pedestrian-dbt
export DBT_PROFILES_DIR=.

PYTHON      ?= python3.13
VENV        := .venv
VENV_BIN    := $(VENV)/bin
PIP         := $(VENV_BIN)/pip
DBT         := $(VENV_BIN)/dbt

.PHONY: setup download merge build deps seed run test docs clean fresh

setup:
	@echo "Creating virtual environment..."
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@echo ""
	@echo "Setup complete. Activate with: source $(VENV_BIN)/activate"

download:
	@echo "Downloading from BOTH sources: CoM current + Zenodo historical..."
	$(VENV_BIN)/python ingest/download_data.py

merge:
	@echo "Merging historical + current into unified raw_pedestrian_counts.csv..."
	$(VENV_BIN)/python ingest/merge_historical.py

deps:
	$(DBT) deps

seed: deps
	$(DBT) seed

run: seed
	$(DBT) run

test: run
	$(DBT) test

build: test

docs: build
	$(DBT) docs generate
	@echo "Docs at http://localhost:8080"
	$(DBT) docs serve

clean:
	rm -rf target/ dbt_packages/ logs/
	rm -f warehouse.duckdb warehouse.duckdb.wal

fresh: clean build
