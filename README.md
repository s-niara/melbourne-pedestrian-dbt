# Melbourne Pedestrian — Analytics Engineering with dbt + DuckDB

An end-to-end analytics engineering project on the City of Melbourne pedestrian
counter network. Raw CSV data lands in a local DuckDB warehouse, is transformed
through staging and mart layers with dbt, and is tested and documented as it goes.

The entire project runs on your laptop in under a minute. No cloud account, no
warehouse credentials, no setup overhead — clone, install, build.

---

## Why this project exists

The City of Melbourne has operated a public network of pedestrian counters since
2009. Hourly counts from roughly 80 sensors are published as open data — a
~250 MB CSV that, in raw form, is hard to analyse.

This project does what an analytics team would do with that data inside a real
warehouse:

- Lands the raw CSV as a managed source
- Normalises types, fixes naming, and builds an explicit staging layer
- Models a dimensional schema (one fact, two dimensions) for downstream analytics
- Adds three analytics tables that answer real business questions
- Tests every layer (uniqueness, not-null, referential integrity, value ranges)
- Generates a clickable lineage and column-level docs site

The point isn't the pedestrian data itself. It's to demonstrate the **shape** of
a production analytics codebase: source declarations, layered models, tests,
docs, reproducibility.

---

## What the data tells us

Three findings that emerge once the marts are built:

**COVID recovery is essentially complete.**
Melbourne CBD pedestrian activity collapsed to ~18% of pre-pandemic levels
during Lockdown 1 (Mar–Jun 2020), and the Stage 4 lockdown of mid-2020 drove
it lower still. By 2023, average daily activity had returned to within 1%
of pre-pandemic baselines.

**Commuter sensors and shopping sensors have opposite weekly patterns.**
Southern Cross Station peaks on weekday mornings and is quiet on weekends.
Bourke Street Mall does the opposite — its weekend midday peak is ~20%
higher than its weekday peak, with most weekend activity concentrated
between 11am and 4pm.

**Sensor turnover matters when interpreting trends.**
Sensors are added, removed, and relocated continuously. Year-on-year
comparisons need to account for which sensors were active across both
periods — otherwise a change in the network looks like a change in
pedestrian behaviour.

---

## Architecture

```
                       ┌──────────────────┐
                       │  City of Melbourne│
                       │   Open Data API   │
                       └────────┬─────────┘
                                │ ingest/download_data.py
                                ▼
                       ┌──────────────────┐
                       │  seeds/*.csv     │
                       │  (raw layer)     │
                       └────────┬─────────┘
                                │ dbt seed
                                ▼
                       ┌──────────────────┐
                       │  main_raw schema │
                       │  in DuckDB       │
                       └────────┬─────────┘
                                │ dbt run (staging)
                                ▼
                       ┌──────────────────┐
                       │  staging/        │
                       │  - stg_pedestrian│
                       │  - stg_sensors   │
                       └────────┬─────────┘
                                │ dbt run (marts)
                                ▼
            ┌───────────────────┼───────────────────┐
            ▼                   ▼                   ▼
      ┌──────────┐       ┌──────────────┐    ┌──────────┐
      │ dim_dates│       │fct_hourly... │    │dim_sensors│
      └────┬─────┘       └──────┬───────┘    └─────┬────┘
           │                    │                   │
           └──────────┬─────────┴───────────────────┘
                      │ dbt run (analytics)
                      ▼
            ┌──────────────────────┐
            │  analytics/          │
            │  - covid_impact      │
            │  - busiest_locations │
            │  - hourly_patterns   │
            └──────────────────────┘
```

| Layer        | Materialisation | Purpose                                            |
|--------------|-----------------|----------------------------------------------------|
| `raw`        | seed (table)    | Untouched copy of the source CSVs                  |
| `staging`    | view            | Clean column names, parse types, no business logic |
| `marts`      | table           | Dimensional model: facts + dimensions              |
| `analytics`  | table           | Question-driven tables ready for visualisation     |

---

## Key design decisions

These were the decisions worth being explicit about — anyone reviewing the
project can see why each choice was made rather than guessing.

**Star schema, not One Big Table.**
Three sensor attributes (location, status, install date) and three date
attributes (weekday, weekend flag, COVID period) appear in nearly every
downstream query. Breaking them into dimensions keeps the fact table narrow
and lets the same dimensions feed every analytical query consistently.

**DuckDB as the warehouse.**
For a portfolio-scale project, DuckDB sidesteps the operational overhead of
Snowflake or BigQuery — no credentials, no cloud account, no spend. Same SQL
syntax as Postgres; same dbt adapter shape as a "real" warehouse. The
transformation logic in this repo would lift unchanged to either Snowflake or
BigQuery.

**Staging models are views; marts are tables.**
Staging models are cheap and benefit from being always-fresh. Marts are
expensive to compute and queried often, so they're materialised. Analytics
tables follow the same pattern as marts — they are read-heavy artifacts.

**Tests at every layer.**
Twenty-six tests in total. Primary key uniqueness on every dimension, not-null
on every key column, referential integrity between fact and dimension tables,
range checks on counts (no negatives) and hour-of-day (0–23 only), plus a
singular test for implausibly large values that would suggest a sensor fault.

**COVID periods as data, not as filters.**
Instead of filtering analytics queries to "before March 2020" or "after
October 2021", `dim_dates` tags every date with a categorical `covid_period`.
Downstream models then group or filter on the category rather than embedding
date arithmetic in every query.

---

## Running it

You need Python 3.9+ on your machine. Nothing else.

```bash
# One-time setup
make setup

# Activate the virtual environment (must do this in each new terminal session)
source .venv/bin/activate

# Build everything: load seeds, run all models, run all tests
make build

# Browse the docs and lineage graph
make docs
```

The `make docs` step opens an interactive web UI at http://localhost:8080
showing every model, every column, every test, and a clickable lineage graph.

To use the **real** City of Melbourne data instead of the synthetic seeds
that ship with the repo:

```bash
make download   # downloads ~250 MB of real hourly counts
make fresh      # rebuilds from scratch with real data
```

---

## Project structure

```
melbourne-pedestrian-dbt/
├── dbt_project.yml             # dbt configuration
├── profiles.yml                # local DuckDB connection (lives in repo, not ~/.dbt)
├── packages.yml                # dbt_utils dependency
├── Makefile                    # one-command lifecycle
├── requirements.txt            # Python deps
│
├── ingest/
│   ├── download_data.py        # fetch real data from data.melbourne.vic.gov.au
│   └── _generate_synthetic.py  # generate the shipped synthetic seeds
│
├── seeds/                      # raw CSVs loaded by 'dbt seed'
│   ├── raw_pedestrian_counts.csv
│   └── raw_sensor_locations.csv
│
├── models/
│   ├── staging/                # cleaned views of source data
│   │   ├── _sources.yml
│   │   ├── _staging.yml
│   │   ├── stg_pedestrian_counts.sql
│   │   └── stg_sensor_locations.sql
│   │
│   └── marts/                  # dimensional model + analytics tables
│       ├── _marts.yml
│       ├── dim_sensors.sql
│       ├── dim_dates.sql
│       ├── fct_hourly_counts.sql
│       └── analytics/
│           ├── covid_impact.sql
│           ├── busiest_locations.sql
│           └── hourly_patterns.sql
│
├── tests/
│   └── assert_counts_plausible.sql   # custom singular test
│
└── macros/                     # reusable Jinja/SQL macros
```

---

## What this project demonstrates

Skills relevant to junior data engineering and analytics engineering roles:

- **SQL transformation modelling** with dbt — staging/marts/analytics layering
- **Dimensional modelling** — star schema with explicit fact and dimension tables
- **Data quality engineering** — tests across uniqueness, not-null, referential
  integrity, value ranges, and custom singular assertions
- **Documentation as code** — every column described in YAML, lineage rendered
  from the codebase, no separate docs to drift out of date
- **Reproducibility** — `make build` rebuilds the entire warehouse from scratch
  in one command, every time
- **Real-world data engineering trade-offs** — synthetic seeds for fast CI,
  real data on demand; views for cheap layers, tables for expensive ones;
  schema-on-load type enforcement; sensor turnover handling

---

## Stack

| Layer              | Tool                     |
|--------------------|--------------------------|
| Transformation     | dbt Core 1.11            |
| Warehouse          | DuckDB                   |
| Source data        | City of Melbourne API    |
| Orchestration      | Make (this is a portfolio project — see [next steps](#next-steps) below) |
| Documentation      | dbt docs (auto-generated)|
| Tests              | dbt + dbt_utils          |

---

## Next steps

Things this project deliberately does **not** include, but a production version
would:

- **Orchestration:** A scheduled Dagster or Airflow DAG. Currently everything
  runs on demand via Make.
- **Incremental models:** The hourly counts table is fully rebuilt every run.
  An incremental materialisation strategy would be more sensible at full scale.
- **CI/CD:** A GitHub Action that runs `dbt build` on every PR.
- **Cloud warehouse:** Same dbt code, pointed at Snowflake or BigQuery.
- **A visualisation layer:** A small Streamlit app or Metabase dashboard
  on top of the analytics tables.

These are deliberately out of scope here — they belong in the companion
"end-to-end pipeline" project.

---

## License

Code: MIT. See [LICENSE](LICENSE).

Source data: City of Melbourne Open Data, Creative Commons Attribution 3.0
Australia.
