"""
download_data.py
================

Downloads the City of Melbourne pedestrian datasets from TWO sources and
writes them to the seeds/ folder, replacing any synthetic placeholder files.

The CoM open data export endpoint only publishes from 2024-06 onwards.
The historical pre-COVID and Lockdown 1 data is preserved in a Monash
University research archive on Zenodo. This script downloads from both
and then `merge_historical.py` combines them into a single dataset.

Usage:
    python ingest/download_data.py                    # download all sources
    python ingest/download_data.py --skip-historical  # skip Zenodo (current data only)
    python ingest/download_data.py --skip-current     # skip CoM API (historical only)

Sources:
    Current (2024+):
      https://data.melbourne.vic.gov.au/api/v2/catalog/datasets/
        pedestrian-counting-system-monthly-counts-per-hour/exports/csv

    Historical (2009 to April 2020):
      https://zenodo.org/records/4656626/files/pedestrian_counts_dataset.zip

    Sensor locations (current):
      https://data.melbourne.vic.gov.au/api/v2/catalog/datasets/
        pedestrian-counting-system-sensor-locations/exports/csv

Licenses:
    CoM data: Creative Commons Attribution 3.0 Australia
    Zenodo data: Same (mirror of CoM open data)
"""
from __future__ import annotations

import argparse
import sys
import urllib.request
import zipfile
from pathlib import Path

SEEDS_DIR = Path(__file__).parent.parent / "seeds"
SEEDS_DIR.mkdir(exist_ok=True, parents=True)

HOURLY_URL_CURRENT = (
    "https://data.melbourne.vic.gov.au/api/v2/catalog/datasets/"
    "pedestrian-counting-system-monthly-counts-per-hour/exports/csv?delimiter=,"
)
SENSORS_URL = (
    "https://data.melbourne.vic.gov.au/api/v2/catalog/datasets/"
    "pedestrian-counting-system-sensor-locations/exports/csv?delimiter=,"
)
HISTORICAL_URL = "https://zenodo.org/records/4656626/files/pedestrian_counts_dataset.zip"


def _download(url: str, target: Path) -> None:
    print(f"  Downloading -> {target.name}")
    try:
        with urllib.request.urlopen(url, timeout=180) as resp:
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


def download_historical_archive() -> Path:
    zip_path = SEEDS_DIR / "_zenodo_historical.zip"
    extract_dir = SEEDS_DIR / "_zenodo_historical"

    print("[Historical] Monash / Zenodo research archive (2009-2020)")
    _download(HISTORICAL_URL, zip_path)

    print("  Extracting...")
    extract_dir.mkdir(exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(extract_dir)

    csv_candidates = list(extract_dir.rglob("*.csv"))
    if not csv_candidates:
        raise FileNotFoundError(f"No CSV found in Zenodo zip at {extract_dir}")

    historical_csv = max(csv_candidates, key=lambda p: p.stat().st_size)
    target = SEEDS_DIR / "raw_pedestrian_counts_historical.csv"
    target.write_bytes(historical_csv.read_bytes())
    print(f"  Extracted: {target.name} ({target.stat().st_size / 1024 / 1024:.1f} MB)")

    zip_path.unlink(missing_ok=True)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="Download Melbourne pedestrian data")
    parser.add_argument("--skip-historical", action="store_true")
    parser.add_argument("--skip-current", action="store_true")
    args = parser.parse_args()

    print("Downloading City of Melbourne pedestrian datasets...")
    print(f"Target directory: {SEEDS_DIR}")
    print()

    if not args.skip_current:
        print("[1/3] Sensor locations (current schema)")
        _download(SENSORS_URL, SEEDS_DIR / "raw_sensor_locations.csv")
        print()

        print("[2/3] Hourly counts - current CoM feed (2024+)")
        _download(HOURLY_URL_CURRENT, SEEDS_DIR / "raw_pedestrian_counts_current.csv")
        print()

    if not args.skip_historical:
        print("[3/3] Hourly counts - historical archive (2009-2020)")
        download_historical_archive()
        print()

    print("Done. Next steps:")
    print("  1. python ingest/merge_historical.py   # combine both sources")
    print("  2. make fresh                          # rebuild against merged data")
    print("  3. python ingest/extract_real_findings.py")


if __name__ == "__main__":
    main()
