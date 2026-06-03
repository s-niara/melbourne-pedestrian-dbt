# Melbourne Pedestrian — Analytics Engineering with dbt + DuckDB

![dbt](https://img.shields.io/badge/dbt-Analytics%20Engineering-orange)
![DuckDB](https://img.shields.io/badge/Warehouse-DuckDB-yellow)
![Python](https://img.shields.io/badge/Python-3.13-blue)
![License](https://img.shields.io/badge/License-MIT-green)

An end-to-end analytics engineering project on the City of Melbourne pedestrian
counter network. Two open data sources — the current CoM API and a Monash
University research archive on Zenodo — are merged into a single warehouse
covering 2009 to today, transformed through staging and mart layers with dbt,
and tested and documented as they go.

The entire project runs on your laptop. No cloud account, no warehouse
credentials, no setup overhead — clone, install, build.

---

## Quick start

```bash
git clone https://github.com/s-niara/melbourne-pedestrian-dbt.git
cd melbourne-pedestrian-dbt

make setup
source .venv/bin/activate
make build
make docs
# Open http://localhost:8080
```

`make build` runs against the small synthetic seeds that ship with the repo
(builds in ~10 seconds). To run against the real ~280MB merged dataset:

```bash
make download    # ~5 min: pulls both CoM current and Zenodo historical archives
make merge       # ~2 min: combines into a single unified file
make fresh       # ~3 min: clean rebuild against ~4M rows
```

---

## Screenshots

### dbt lineage graph
![dbt Lineage](assets/screenshots/dbt-lineage.png)

### Generated documentation site
![dbt Docs](assets/screenshots/dbt-docs.png)

### Query results from DuckDB
![DuckDB Query](assets/screenshots/query-results.png)

---

## Project snapshot

- **~280MB real-world dataset** merged from two open data sources
- **136 sensors** across the Melbourne CBD network
- **4.1 million hourly observations** spanning 2009 to 2026
- Built with **dbt + DuckDB**
- **28 automated data quality tests** across staging, marts, and analytics
- **Star schema** dimensional model with documented surrogate keys
- Full rebuild from raw data in **under 5 minutes**
- Interactive lineage + column-level documentation site

---

## Why this project exists

The City of Melbourne has operated a public network of pedestrian counters since
2009. Hourly counts are published as open data, with historical observations
preserved in a Monash University research archive. In raw form, the data is
hard to work with — schemas have changed, ID columns have collisions, and the
two data sources use incompatible formats.

This project does what an analytics team would do with that data inside a real
warehouse:

- Lands two raw sources (current CoM API + historical Zenodo archive) as
  managed seeds
- Merges them into a unified schema, documenting the coverage gap honestly
- Normalises types, fixes naming, builds an explicit staging layer
- Constructs a proper surrogate primary key in staging to work around a
  defect in the source data's ID column
- Models a dimensional schema (one fact, two dimensions) for analytics
- Adds three analytics tables that answer real business questions
- Tests every layer (uniqueness, not-null, referential integrity, value
  ranges, plus a custom singular plausibility check)
- Generates a clickable lineage and column-level docs site

The point isn't the pedestrian data itself. It's to demonstrate the *shape* of
a production analytics codebase: source declarations, layered models, tests,
docs, reproducibility — and how that architecture absorbs real-world data
quality and schema drift problems.

---

## What the data shows

Per-sensor pedestrian activity across each pandemic phase, computed by the
`covid_impact` analytics model. The per-sensor framing matters because the
sensor network has expanded substantially over the dataset's lifetime (see
finding 3 below) — comparing absolute daily totals would be misleading.

**Finding 1. Lockdown 1 dropped pedestrian activity to roughly one-sixth of
pre-pandemic levels.**
Across the 40-day Lockdown 1 window (22 March – 30 April 2020), average daily
counts per sensor fell to **1,218 — 16.8% of the pre-COVID baseline** of 7,229
per sensor. An 83% drop in foot traffic, sustained over six weeks. The
historical archive ends April 30, 2020, so deeper troughs in later lockdowns
are not captured here.

**Finding 2. Post-COVID activity has recovered to slightly above pre-pandemic
levels.**
Per-sensor daily activity in 2024–2026 averages **8,281 — 114.5% of the
pre-COVID baseline**. A modest but real recovery, consistent with population
growth and a return to office and tourism in central Melbourne.

**Finding 3. The pedestrian counter network has expanded dramatically.**
The network grew from **14 sensors in 2009 to 102 active sensors in 2025** — a
seven-fold expansion. Year-on-year comparisons of absolute totals across this
period would conflate network growth with behavioural change, which is why
the analytics in this project measure per-sensor averages rather than
network-wide totals.

**Finding 4. Town Hall (West) is currently Melbourne's busiest single
pedestrian location.**
Active since March 2009, the Town Hall (West) sensor recorded **26 million
counts** in the Post-COVID window alone — an average of about 1,487
pedestrians every hour. The top five busiest current locations:

| Rank | Location                              | Total counts | Avg/hr |
|-----:|---------------------------------------|-------------:|-------:|
| 1    | Town Hall (West)                      | 26,025,143   | 1,487  |
| 2    | Flinders Lane–Swanston St (West)      | 24,185,585   | 1,391  |
| 3    | Elizabeth St – Flinders St (East)     | 21,260,693   | 1,217  |
| 4    | QV2 Apartments, 300 Swanston Street   | 21,131,621   | 1,212  |
| 5    | Melbourne Central                     | 19,746,013   | 1,128  |

**Finding 5. Weekend foot traffic at Town Hall now exceeds weekday foot
traffic.**
Weekday activity peaks at around 3,260 pedestrians per hour at lunchtime;
weekend activity peaks higher, at **3,760 pedestrians per hour around
1–2 pm**. Weekend overnight activity (midnight–3 am) is three to four times
higher than weekday overnight activity — a strong signal of central
Melbourne's late-night and weekend leisure economy.

---

## A real engineering story: what this dataset taught me

Most of the value of this project isn't in the SQL — it's in what happened
between the raw data and the warehouse. Five real data quality and ingestion
issues surfaced during the build, and each one is documented in the codebase
as well as here:

**1. Schema drift in the upstream feed.**
Partway through the build, the City of Melbourne updated their open data
schema. The hourly counts feed had previously published columns like
`Sensor_ID`, `Date_Time`, `Time`, and `Hourly_Counts`. The current feed
publishes `location_id`, `sensing_date`, `hourday`, `direction_1`,
`direction_2`, and `pedestriancount` — a substantive change that included
adding directional flow data per sensor-hour.

This is a textbook upstream contract change — the kind of thing that breaks
downstream pipelines if not handled deliberately. The fix illustrates why
this project's layered architecture matters: the **staging layer absorbed
the entire change**. `stg_sensor_locations.sql` renames the source's new
`location_id` back to `sensor_id` (semantically clearer downstream), and
`stg_pedestrian_counts.sql` constructs a proper `counted_at` timestamp from
`sensing_date + hourday` and surfaces the new directional counts. The marts
and analytics layers — `dim_sensors`, `dim_dates`, `fct_hourly_counts`, all
three analytics tables — required zero changes. All 28 tests continued to
pass. This is the layered-architecture promise paying off in practice.

**2. The source's primary key isn't actually unique.**
While running tests against the real data, the uniqueness test on
`fct_hourly_counts.count_id` failed on 73,913 rows. Tracing it back: the
source constructs `id` by concatenating `location_id + hour + date` as
strings, without zero-padding. So `location_id=3 + hour=19 + date=20251227`
and `location_id=31 + hour=9 + date=20251227` both produce the same string
ID, `31920251227`. Two completely different observations end up sharing a
key because of how the source built it.

The fix preserves the source `id` for traceability (renamed to
`source_row_id`) and constructs a proper surrogate key in staging:
`md5(sensor_id || '_' || date || '_' || hour)`. The surrogate is what the
uniqueness test runs against. The source ID stays visible in the schema as
documentation of the upstream defect.

**3. The current data feed only covers 2024 onwards.**
After confirming the schema fix worked, a different problem emerged: the
CoM open data export only publishes from June 2024 onwards. None of the
COVID-era observations were available from that endpoint, despite the
dataset's own description claiming coverage from 2009. The historical
window had to come from somewhere else.

A Monash University research archive on Zenodo preserves the 2009–April
2020 window of the CoM data — about 3.1 million hourly observations across
66 sensors that existed before the network expansion. This project pulls
from **both sources**, normalises both into the current schema in a merge
script, and writes a single unified seed file ready for dbt. The coverage
gap (May 2020 – May 2024) is documented honestly in the README and is
itself a real finding about the limits of public open data feeds.

**4. The historical archive ships as `.tsf`, not CSV.**
Zenodo bundles the historical pedestrian dataset in the Monash Time Series
Format (`.tsf`) — a research format where each line of the data section is
one sensor's complete time series, with hourly values comma-separated and
missing observations marked with `?`. The parser in
`ingest/merge_historical.py` implements the format spec, maps Monash series
names (`T1`, `T2`, ... `T66`) to City of Melbourne sensor IDs, and produces
rows in the unified schema. Sensors that have since been retired from the
CoM network — about 645,000 historical rows — are filtered out to preserve
referential integrity with `dim_sensors`.

**5. CSV-sniffer ambiguity at the seed step.**
The merged file is ~280MB with 4 million rows. The first 2.5 million rows
come from the historical archive and contain no commas in any field. When
DuckDB's CSV auto-sniffer inspected this prefix, it concluded the file had
no quote character. It then mis-parsed the current-data rows further down —
which have `"-37.8, 144.96"` lat/lon strings in the `location` field — by
splitting on the comma inside the quoted field. The fix: write the merged
output with `csv.QUOTE_ALL` so every field is consistently quoted from row
1, leaving no ambiguity for the sniffer.

Each of these required noticing the failure (the tests did most of that
work), diagnosing the cause, and fixing it in the right layer. None
required tearing the project down and starting over — which is the
strongest argument for the layered architecture this project uses.

---

## Architecture

```
                       ┌──────────────────────┐         ┌──────────────────────┐
                       │ City of Melbourne     │         │ Monash / Zenodo      │
                       │ Open Data API (2024+) │         │ Research Archive     │
                       └──────────┬───────────┘         │ (2009–April 2020)    │
                                  │                     └──────────┬───────────┘
                                  │ ingest/download_data.py        │
                                  ▼                                ▼
                       ┌──────────────────────┐         ┌──────────────────────┐
                       │ current.csv (~120MB) │         │ historical.tsf (~12MB)│
                       └──────────┬───────────┘         └──────────┬───────────┘
                                  │                                │
                                  └────────────┬───────────────────┘
                                               │ ingest/merge_historical.py
                                               ▼
                                  ┌──────────────────────┐
                                  │ raw_pedestrian_counts.csv │
                                  │ unified schema, ~280MB    │
                                  └──────────┬───────────┘
                                             │ dbt seed
                                             ▼
                                  ┌──────────────────────┐
                                  │ main_raw schema      │
                                  └──────────┬───────────┘
                                             │ dbt run (staging — VIEWS)
                                             ▼
                                  ┌──────────────────────┐
                                  │ stg_pedestrian_counts│
                                  │ stg_sensor_locations │
                                  └──────────┬───────────┘
                                             │ dbt run (marts — TABLES)
                                             ▼
                          ┌──────────────────┼───────────────────┐
                          ▼                  ▼                   ▼
                   ┌──────────┐       ┌─────────────┐     ┌──────────┐
                   │ dim_dates│       │ fct_hourly_ │     │dim_sensors│
                   │          │       │ counts      │     │           │
                   └────┬─────┘       └──────┬──────┘     └─────┬────┘
                        │                    │                  │
                        └──────────┬─────────┴──────────────────┘
                                   │ dbt run (analytics — TABLES)
                                   ▼
                         ┌──────────────────────┐
                         │ covid_impact         │
                         │ busiest_locations    │
                         │ hourly_patterns      │
                         └──────────────────────┘
```

| Layer        | Materialisation | Purpose                                            |
|--------------|-----------------|----------------------------------------------------|
| `raw`        | seed (table)    | Untouched copy of the unified source CSV           |
| `staging`    | view            | Clean column names, parse types, surrogate keys    |
| `marts`      | table           | Dimensional model: facts + dimensions              |
| `analytics`  | table           | Question-driven tables ready for visualisation     |

---

## Key design decisions

**Star schema, not One Big Table.**
Three sensor attributes (location, status, install date) and three date
attributes (weekday, weekend flag, COVID period) appear in nearly every
downstream query. Breaking them into dimensions keeps the fact table narrow
and lets the same dimensions feed every analytical query consistently.

**DuckDB as the warehouse.**
For a portfolio-scale project, DuckDB sidesteps the operational overhead of
Snowflake or BigQuery — no credentials, no cloud account, no spend. Same SQL
syntax as Postgres; same dbt adapter shape as a "real" warehouse. The
transformation logic in this repo would lift unchanged to either Snowflake
or BigQuery.

**Staging models are views; marts are tables.**
Staging models are cheap and benefit from being always-fresh. Marts are
expensive to compute and queried often, so they're materialised. Analytics
tables follow the same pattern as marts — they're read-heavy artefacts.

**Tests at every layer.**
Twenty-eight tests in total. Primary key uniqueness on every dimension and
on the fact table's `row_uid` surrogate, not-null on every key column,
referential integrity between fact and dimension tables, range checks on
counts (no negatives) and hour-of-day (0–23 only), plus a singular test for
implausibly large values that would suggest a sensor fault. One test
(`installation_date` not-null) runs at `warn` severity instead of `error`,
because one sensor was upgraded by CoM and lost its install date — a
defensible NULL, documented in the staging YAML.

**COVID periods as data, not as filters.**
Instead of filtering analytics queries to "before March 2020" or "after
October 2021", `dim_dates` tags every date with a categorical
`covid_period`. Downstream models then group or filter on the category
rather than embedding date arithmetic in every query.

**Per-sensor analysis, not network-wide totals.**
Because the network has grown 7× since 2009, any comparison of absolute
daily counts across the COVID windows would conflate network growth with
behavioural change. The analytics models normalise to per-sensor averages
so the comparisons are apples-to-apples.

**Synthetic seeds for fast clones; real data on demand.**
The repo ships with small synthetic seed files matching the unified schema
so the project builds end-to-end in seconds on a fresh clone. `make
download` and `make merge` swap in the real data when you want substantive
analysis. Synthetic generation is in `ingest/_generate_synthetic.py` for
transparency.

---

## Project structure

```
melbourne-pedestrian-dbt/
├── dbt_project.yml                # dbt configuration
├── profiles.yml                   # local DuckDB connection
├── packages.yml                   # dbt_utils dependency
├── Makefile                       # setup, download, merge, build, docs targets
├── requirements.txt               # Python deps
│
├── ingest/
│   ├── download_data.py           # fetch from CoM API + Zenodo
│   ├── merge_historical.py        # TSF parser + schema bridge + unified output
│   ├── _generate_synthetic.py     # generate the shipped synthetic seeds
│   └── extract_real_findings.py   # surface real-data numbers for the README
│
├── seeds/                         # raw CSVs loaded by 'dbt seed'
│   ├── raw_pedestrian_counts.csv
│   └── raw_sensor_locations.csv
│
├── models/
│   ├── staging/                   # cleaned views of source data
│   │   ├── _sources.yml
│   │   ├── _staging.yml
│   │   ├── stg_pedestrian_counts.sql
│   │   └── stg_sensor_locations.sql
│   │
│   └── marts/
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
└── macros/
    └── hours_between.sql
```

---

## What this project demonstrates

Skills relevant to junior analytics engineering and data engineering roles:

- **SQL transformation modelling** with dbt — staging/marts/analytics layering
- **Dimensional modelling** — star schema with explicit fact and dimensions
- **Multi-source data integration** — Zenodo (.tsf) + CoM API (CSV) into a
  single unified warehouse, with schema bridging in the merge step
- **Data quality engineering** — tests across uniqueness, not-null,
  referential integrity, value ranges, and custom singular assertions; real
  source-side defects caught and handled rather than ignored
- **Surrogate key design** — proper primary keys constructed when the source
  data's "id" column is not actually unique
- **Schema drift handling** — upstream contract change absorbed entirely at
  the staging layer
- **Documentation as code** — every column described in YAML, lineage
  rendered from the codebase
- **Reproducibility** — full warehouse rebuild from raw data in one command
- **Real-world ETL gotchas** — CSV-sniffer quote-character ambiguity, NULL
  handling across schema versions, retired-sensor referential integrity
  preservation

---

## Stack

| Layer              | Tool                     |
|--------------------|--------------------------|
| Transformation     | dbt Core 1.11            |
| Warehouse          | DuckDB 1.10              |
| Source data        | CoM API + Zenodo archive |
| Orchestration      | Make (this is a portfolio project — see next steps) |
| Documentation      | dbt docs (auto-generated)|
| Tests              | dbt + dbt_utils          |

---

## Next steps

Things this project deliberately does *not* include, but a production
version would:

- **Orchestration:** a scheduled Dagster or Airflow DAG. Currently everything
  runs on demand via Make.
- **Incremental models:** the hourly counts table is fully rebuilt every
  run. An incremental materialisation strategy would be more sensible at
  full production scale.
- **CI/CD:** a GitHub Action that runs `dbt build` on every PR.
- **Cloud warehouse:** same dbt code, pointed at Snowflake or BigQuery.
- **Schema contract tests:** automated alerts when an upstream column rename
  or type change occurs, so the build fails fast and predictably.
- **A visualisation layer:** a small Streamlit app or Metabase dashboard on
  top of the analytics tables.

These are out of scope here — they belong in the companion "end-to-end
pipeline" project.

---

## License

Code: MIT. See [LICENSE](LICENSE).

Source data:
- City of Melbourne Open Data, Creative Commons Attribution 3.0 Australia
- Monash University research archive on Zenodo (DOI: 10.5281/zenodo.4656626),
  same CoM data preserved for research use under the same license
