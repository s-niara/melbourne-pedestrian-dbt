"""
merge_historical.py
===================

Merges two pedestrian data sources into a single CSV ready for dbt seed:

  seeds/_zenodo_historical/pedestrian_counts_dataset.tsf  ← Monash/Zenodo (2009-2020)
  seeds/raw_pedestrian_counts_current.csv                 ← CoM API current (2024+)

The .tsf format is the Monash Time Series Forecasting format. Each line in
the data section is ONE sensor's entire time series, with comma-separated
hourly values starting from a given timestamp. Missing values are "?".

Output: seeds/raw_pedestrian_counts.csv (combined, unified schema matching
the current CoM API: id, location_id, sensing_date, hourday, direction_1,
direction_2, pedestriancount, sensor_name, location).

For historical rows, direction_1, direction_2, and location are empty
(the old CoM schema did not publish them).
"""
from __future__ import annotations

import csv
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

SEEDS_DIR = Path(__file__).parent.parent / "seeds"

HIST_TSF = SEEDS_DIR / "_zenodo_historical" / "pedestrian_counts_dataset.tsf"
HIST_CSV = SEEDS_DIR / "raw_pedestrian_counts_historical.csv"
CURR_PATH = SEEDS_DIR / "raw_pedestrian_counts_current.csv"
OUT_PATH = SEEDS_DIR / "raw_pedestrian_counts.csv"


def map_series_name_to_location_id(series_name: str) -> int | None:
    """
    Monash series names like 'T1', 'T2', ... map to City of Melbourne
    sensor / location IDs 1, 2, ... The Monash snapshot covers the 66
    sensors that existed up to April 2020.
    """
    m = re.match(r"^T(\d+)$", series_name.strip())
    if m:
        return int(m.group(1))
    return None


def parse_tsf_file(tsf_path: Path):
    """Yields (series_name, start_timestamp_or_None, [values])."""
    col_names = []
    found_data_tag = False
    started_reading_data = False

    with tsf_path.open("r", encoding="cp1252") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            if line.startswith("@"):
                if line.startswith("@data"):
                    found_data_tag = True
                    continue
                parts = line.split(" ")
                if line.startswith("@attribute") and len(parts) == 3:
                    col_names.append(parts[1])
                continue

            if not found_data_tag:
                continue
            started_reading_data = True

            parts = line.split(":")
            if len(parts) < 2:
                continue

            series_attrs = parts[:-1]
            values_csv = parts[-1]

            attrs = {}
            for i, name in enumerate(col_names):
                if i < len(series_attrs):
                    attrs[name] = series_attrs[i]

            start_ts = None
            start_ts_raw = attrs.get("start_timestamp", "")
            if start_ts_raw:
                for fmt in ("%Y-%m-%d %H-%M-%S", "%Y-%m-%d %H:%M:%S"):
                    try:
                        start_ts = datetime.strptime(start_ts_raw, fmt)
                        break
                    except ValueError:
                        continue

            series_name = attrs.get("series_name", "UNKNOWN")
            values = values_csv.split(",")
            yield series_name, start_ts, values

    if not started_reading_data:
        raise ValueError(f"No data found in {tsf_path}")


def load_valid_sensor_ids() -> set[int]:
    """
    Load the set of sensor IDs from the current sensor master file.
    The Monash historical data may reference sensors that have since been
    removed from the CoM network; we exclude those from the merge to
    preserve referential integrity.
    """
    sensors_path = SEEDS_DIR / "raw_sensor_locations.csv"
    if not sensors_path.exists():
        return set()
    valid = set()
    with sensors_path.open("r", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                valid.add(int(row.get("location_id") or row.get("sensor_id") or 0))
            except (ValueError, TypeError):
                continue
    return valid


def process_historical_tsf(out_writer, valid_sensor_ids: set[int]) -> tuple[int, str, str]:
    if not HIST_TSF.exists():
        print(f"  Skipping historical (TSF): {HIST_TSF} not found")
        return 0, "", ""

    rows_written = 0
    skipped_for_unknown_sensor = 0
    min_date = "9999-99-99"
    max_date = "0000-00-00"
    unmapped = []

    print(f"  Reading {HIST_TSF.name}...")
    print(f"  Valid sensor IDs in current master: {len(valid_sensor_ids)}")
    series_count = 0

    for series_name, start_ts, values in parse_tsf_file(HIST_TSF):
        series_count += 1
        location_id = map_series_name_to_location_id(series_name)
        if location_id is None:
            unmapped.append(series_name)
            continue

        # Referential integrity: skip historical data for sensors that have
        # since been removed from the CoM network. The current sensor master
        # file is the source of truth for which sensors exist.
        if valid_sensor_ids and location_id not in valid_sensor_ids:
            skipped_for_unknown_sensor += sum(
                1 for v in values if v.strip() not in ("?", "")
            )
            continue

        # Default to May 1 2009 if no start timestamp given (shouldn't happen,
        # but Monash spec allows it for some datasets).
        current_ts = start_ts or datetime(2009, 5, 1)

        for val in values:
            val = val.strip()
            if val == "?" or val == "":
                current_ts += timedelta(hours=1)
                continue
            try:
                count = int(float(val))
            except ValueError:
                current_ts += timedelta(hours=1)
                continue

            iso_date = current_ts.strftime("%Y-%m-%d")
            hour = current_ts.hour
            row_id = f"{location_id}{iso_date.replace('-', '')}{hour:02d}"

            out_writer.writerow([
                row_id, location_id, iso_date, hour,
                "", "", count, f"T{location_id}", "",
            ])
            rows_written += 1
            if iso_date < min_date:
                min_date = iso_date
            if iso_date > max_date:
                max_date = iso_date

            current_ts += timedelta(hours=1)

            if rows_written % 500000 == 0:
                print(f"    ...{rows_written:,} historical rows processed")

    print(f"  Historical: {rows_written:,} rows from {series_count} series ({min_date} to {max_date})")
    if skipped_for_unknown_sensor:
        print(f"  Skipped {skipped_for_unknown_sensor:,} rows for sensors not in current master")
    if unmapped:
        print(f"  Unmapped series (first 5): {unmapped[:5]}")
    return rows_written, min_date, max_date


def process_current(out_writer) -> tuple[int, str, str]:
    if not CURR_PATH.exists():
        print(f"  Skipping current: {CURR_PATH.name} not found")
        return 0, "", ""

    rows_written = 0
    min_date = "9999-99-99"
    max_date = "0000-00-00"

    with CURR_PATH.open("r", newline="") as f:
        reader = csv.reader(f)
        next(reader)
        for row in reader:
            if len(row) < 9:
                continue
            out_writer.writerow(row)
            rows_written += 1
            if row[2] < min_date:
                min_date = row[2]
            if row[2] > max_date:
                max_date = row[2]
            if rows_written % 500000 == 0:
                print(f"    ...{rows_written:,} current rows processed")

    print(f"  Current: {rows_written:,} rows ({min_date} to {max_date})")
    return rows_written, min_date, max_date


def main() -> None:
    print("Merging historical (.tsf) + current (CSV)...")
    print(f"Output: {OUT_PATH}")
    print()

    if not HIST_TSF.exists() and not CURR_PATH.exists():
        print("ERROR: Neither source file exists. Run download_data.py first.")
        sys.exit(1)

    with OUT_PATH.open("w", newline="") as out_f:
        # Use QUOTE_ALL so every field is consistently quoted from row 1.
        # This prevents DuckDB's CSV auto-sniffer from misjudging the quote
        # character — without this, the first ~2.5M historical rows (which
        # have no commas requiring escaping) cause it to decide there is no
        # quote character, and it then mis-parses the current-data rows
        # whose `location` field contains an embedded comma.
        writer = csv.writer(out_f, quoting=csv.QUOTE_ALL)
        writer.writerow([
            "id", "location_id", "sensing_date", "hourday",
            "direction_1", "direction_2", "pedestriancount",
            "sensor_name", "location",
        ])
        valid_sensor_ids = load_valid_sensor_ids()
        hist_n, hist_min, hist_max = process_historical_tsf(writer, valid_sensor_ids)
        curr_n, curr_min, curr_max = process_current(writer)

    total = hist_n + curr_n
    print()
    print("=" * 60)
    print("MERGE COMPLETE")
    print("=" * 60)
    print(f"  Historical rows:   {hist_n:>10,}  ({hist_min or 'N/A'} to {hist_max or 'N/A'})")
    print(f"  Current rows:      {curr_n:>10,}  ({curr_min or 'N/A'} to {curr_max or 'N/A'})")
    print(f"  Total merged:      {total:>10,}")
    print(f"  Output:            {OUT_PATH.name}  ({OUT_PATH.stat().st_size / 1024 / 1024:.1f} MB)")
    print()
    if hist_max and curr_min and hist_max < curr_min:
        print(f"  Gap in coverage:   {hist_max} to {curr_min}")
        print("  (No public source available for this period.)")
    print()

    if CURR_PATH.exists():
        CURR_PATH.unlink()
        print(f"  Cleaned up intermediate: {CURR_PATH.name}")
    print()
    print("Next: make fresh")


if __name__ == "__main__":
    main()
