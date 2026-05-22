"""
download_data.py
================

Downloads the real City of Melbourne pedestrian datasets and writes them to
the seeds/ folder, replacing any synthetic placeholder files.

Usage:
    python ingest/download_data.py            # download both datasets
    python ingest/download_data.py --sample   # truncate hourly counts to last 3 years

Why this exists:
- The dbt project ships with small synthetic CSVs so it can be cloned
  and run instantly without an internet round-trip.
- Running this script gives you the real ~250MB of City of Melbourne
  hourly data so the analytics tables reflect actual pedestrian flows.

Source endpoints:
    https://data.melbourne.vic.gov.au/api/v2/catalog/datasets/
        pedestrian-counting-system-monthly-counts-per-hour/exports/csv

    https://data.melbourne.vic.gov.au/api/v2/catalog/datasets/
        pedestrian-counting-system-sensor-locations/exports/csv

License of source data: Creative Commons Attribution 3.0 Australia.
Attribution: City of Melbourne Open Data.
"""
from __future__ import annotations

import argparse
import csv
import sys
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

SEEDS_DIR = Path(__file__).parent.parent / "seeds"
SEEDS_DIR.mkdir(exist_ok=True, parents=True)

HOURLY_URL = (
    "https://data.melbourne.vic.gov.au/api/v2/catalog/datasets/"
    "pedestrian-counting-system-monthly-counts-per-hour/exports/csv?delimiter=,"
)
SENSORS_URL = (
    "https://data.melbourne.vic.gov.au/api/v2/catalog/datasets/"
    "pedestrian-counting-system-sensor-locations/exports/csv?delimiter=,"
)


def _download(url: str, target: Path) -> None:
    """Stream a URL to a local file with a progress message."""
    print(f"  Downloading -> {target.name}")
    try:
        with urllib.request.urlopen(url, timeout=60) as resp:
            with target.open("wb") as f:
                while True:
                    chunk = resp.read(64 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
    except Exception as e:
        print(f"  ERROR: failed to download {target.name}: {e}", file=sys.stderr)
        sys.exit(1)
    print(f"  Done: {target.stat().st_size / 1024 / 1024:.1f} MB")


def _sample_recent_years(path: Path, years: int) -> None:
    """
    Trim the hourly counts file to the most recent N years.
    Useful if you want a smaller dataset for faster dbt runs.

    The hourly file uses Date_Time formatted as dd/mm/yyyy HH:MM:SS.
    """
    print(f"  Sampling: keeping last {years} years only...")
    cutoff = datetime.now() - timedelta(days=365 * years)
    tmp = path.with_suffix(".tmp.csv")
    kept = 0
    dropped = 0
    with path.open("r", newline="") as src, tmp.open("w", newline="") as dst:
        reader = csv.reader(src)
        writer = csv.writer(dst)
        header = next(reader)
        writer.writerow(header)
        # Locate the Date_Time column
        dt_idx = header.index("Date_Time") if "Date_Time" in header else 1
        for row in reader:
            try:
                dt = datetime.strptime(row[dt_idx], "%d/%m/%Y %H:%M:%S")
            except (ValueError, IndexError):
                writer.writerow(row)
                kept += 1
                continue
            if dt >= cutoff:
                writer.writerow(row)
                kept += 1
            else:
                dropped += 1
    tmp.replace(path)
    print(f"  Kept {kept:,} rows, dropped {dropped:,} rows")


def main() -> None:
    parser = argparse.ArgumentParser(description="Download real Melbourne pedestrian data")
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Trim hourly counts to last 3 years for faster local runs",
    )
    args = parser.parse_args()

    print("Downloading City of Melbourne pedestrian datasets...")
    print(f"Target directory: {SEEDS_DIR}")
    print()

    print("[1/2] Sensor locations")
    _download(SENSORS_URL, SEEDS_DIR / "raw_sensor_locations.csv")
    print()

    print("[2/2] Hourly counts (this is the big one, can take a few minutes)")
    _download(HOURLY_URL, SEEDS_DIR / "raw_pedestrian_counts.csv")

    if args.sample:
        _sample_recent_years(SEEDS_DIR / "raw_pedestrian_counts.csv", years=3)

    print()
    print("Done. Next steps:")
    print("  1. dbt seed       # load the CSVs into DuckDB")
    print("  2. dbt build      # run all models + tests")
    print("  3. dbt docs serve # browse the lineage and docs")


if __name__ == "__main__":
    main()
