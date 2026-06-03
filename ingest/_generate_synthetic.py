"""
Generate synthetic pedestrian count data matching the current
City of Melbourne API schema (as of late 2025/2026).

The REAL data is downloaded via ingest/download_data.py from
https://data.melbourne.vic.gov.au

This script produces small, deterministic seed files that match
the real schema exactly, so the dbt project compiles and runs
even before the real data is downloaded.

SCHEMA NOTE: The CoM API was updated in 2024/2025 to publish
direction-specific counts inline with each row. The previous
schema used Year/Month/Mdate/Day/Time/Sensor_ID/Sensor_Name/Hourly_Counts.
The current schema uses location_id/sensing_date/hourday/direction_1/
direction_2/pedestriancount. This script targets the current schema.
"""
from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

SEEDS_DIR = Path(__file__).parent.parent / "seeds"
SEEDS_DIR.mkdir(exist_ok=True, parents=True)

random.seed(42)

# A small, realistic set of sensors drawn from real CoM sensor IDs / names.
# (location_id, sensor_description, sensor_name, install_date, note, location_type,
#  status, dir_1, dir_2, lat, lon)
SENSORS = [
    (3,  "Melbourne Central",            "Swa295_T",   "2009-03-25", "",                                "Outdoor", "A", "North", "South", -37.81101524, 144.96429485),
    (5,  "Princes Bridge",                "PriNW_T",    "2009-03-26", "Replace with: 00:6e:02:01:9e:54", "Outdoor", "A", "North", "South", -37.81874249, 144.96787656),
    (9,  "Southern Cross Station",        "Col700_T",   "2009-03-23", "",                                "Outdoor", "A", "East",  "West",  -37.81982992, 144.95102555),
    (11, "Waterfront City",               "WatCit_T",   "2009-03-23", "",                                "Outdoor", "A", "East",  "West",  -37.81564989, 144.93970694),
    (12, "New Quay",                      "NewQ_T",     "2009-01-21", "",                                "Outdoor", "A", "East",  "West",  -37.81457988, 144.94292398),
    (58, "Bourke St-Russell St (West)",   "Bou688_T",   "2014-08-13", "",                                "Outdoor", "A", "East",  "West",  -37.81686075, 144.95358075),
    (66, "QV Market - Queen St (West)",   "QVN_T",      "2019-08-30", "",                                "Outdoor", "A", "North", "South", -37.81057846, 144.96444294),
    (69, "Flinders St-Degraves St",       "FLDegC_T",   "2014-12-02", "",                                "Outdoor", "A", "North", "South", -37.81687226, 144.96559144),
    (76, "Kensington Maccaulay Rd",       "KenMac_T",   "2021-07-15", "",                                "Outdoor", "A", "East",  "West",  -37.79453803, 144.93036194),
    (79, "Flinders St Station",           "FliSS_T",    "2009-03-25", "",                                "Outdoor", "A", "North", "South", -37.81794046, 144.96616678),
    (94, "Town Hall (West)",              "TwnHW_T",    "2009-03-23", "",                                "Outdoor", "A", "North", "South", -37.81484000, 144.96670000),
    (97, "Bourke Street Mall (North)",    "BkMallN_T",  "2009-03-23", "",                                "Outdoor", "A", "East",  "West",  -37.81360000, 144.96310000),
    (98, "Bourke Street Mall (South)",    "BkMallS_T",  "2009-03-23", "",                                "Outdoor", "A", "East",  "West",  -37.81370000, 144.96330000),
    (104, "Lygon St (East)",              "Lyg_T",      "2019-08-30", "",                                "Outdoor", "A", "North", "South", -37.79950000, 144.96760000),
    (108, "Alfred Place",                 "AlfP_T",     "2017-12-04", "",                                "Outdoor", "A", "North", "South", -37.81280000, 144.97120000),
]

# Per-sensor behavioural profile.
SENSOR_PROFILES = {
    3:   (3800, 4500, "shopping"),
    5:   (2400, 1800, "leisure"),
    9:   (5000, 1500, "commuter"),
    11:  (900,  1100, "leisure"),
    12:  (1100, 1800, "leisure"),
    58:  (3200, 2400, "mixed"),
    66:  (1200, 2200, "shopping"),
    69:  (2800, 2400, "mixed"),
    76:  (700,  600,  "neighbourhood"),
    79:  (4600, 3200, "commuter"),
    94:  (4500, 2200, "commuter"),
    97:  (3500, 4200, "shopping"),
    98:  (3300, 4000, "shopping"),
    104: (900,  1100, "neighbourhood"),
    108: (1400, 1600, "leisure"),
}


def write_sensor_locations() -> None:
    """Write a sensors file matching the current real CoM schema."""
    path = SEEDS_DIR / "raw_sensor_locations.csv"
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "location_id", "sensor_description", "sensor_name",
            "installation_date", "note", "location_type", "status",
            "direction_1", "direction_2", "latitude", "longitude", "location",
        ])
        for s in SENSORS:
            (loc_id, desc, name, install, note, loc_type,
             status, d1, d2, lat, lon) = s
            location_text = f"{lat}, {lon}"
            w.writerow([loc_id, desc, name, install, note, loc_type,
                        status, d1, d2, lat, lon, location_text])
    print(f"Wrote {path} ({len(SENSORS)} sensors)")


def hourly_total_count(loc_id: int, dt: datetime) -> int:
    """Plausible synthetic TOTAL count for a (sensor, datetime)."""
    profile = SENSOR_PROFILES.get(loc_id, (1500, 1500, "mixed"))
    weekday_peak, weekend_peak, character = profile

    is_weekend = dt.weekday() >= 5
    base_peak = weekend_peak if is_weekend else weekday_peak
    hour = dt.hour

    if character == "commuter":
        shape = [0.02, 0.01, 0.005, 0.005, 0.01, 0.05, 0.20, 0.60, 0.95, 0.65, 0.45, 0.55,
                 0.65, 0.55, 0.50, 0.55, 0.75, 1.00, 0.80, 0.45, 0.30, 0.20, 0.12, 0.06]
    elif character == "shopping":
        shape = [0.02, 0.01, 0.01, 0.01, 0.01, 0.02, 0.05, 0.10, 0.25, 0.55, 0.80, 0.95,
                 1.00, 0.95, 0.90, 0.85, 0.80, 0.75, 0.60, 0.45, 0.30, 0.20, 0.12, 0.06]
    elif character == "leisure":
        shape = [0.03, 0.02, 0.01, 0.01, 0.02, 0.03, 0.08, 0.20, 0.40, 0.60, 0.75, 0.85,
                 0.95, 1.00, 0.95, 0.90, 0.85, 0.75, 0.65, 0.50, 0.40, 0.30, 0.20, 0.10]
    else:
        shape = [0.03, 0.02, 0.01, 0.01, 0.02, 0.05, 0.12, 0.30, 0.55, 0.65, 0.70, 0.80,
                 0.85, 0.80, 0.75, 0.78, 0.85, 0.90, 0.75, 0.55, 0.40, 0.28, 0.18, 0.08]

    multiplier = shape[hour]
    season_factor = 0.85 if dt.month in (6, 7, 8) else (1.10 if dt.month in (12, 1) else 1.0)
    noise = random.uniform(0.85, 1.15)

    return max(0, int(base_peak * multiplier * season_factor * noise))


def split_count(total: int) -> tuple[int, int]:
    """Split a total count into two directional counts that sum back to it."""
    if total <= 0:
        return (0, 0)
    bias = random.uniform(0.35, 0.65)
    d1 = int(total * bias)
    d2 = total - d1
    return (d1, d2)


def write_hourly_counts(start: datetime, end: datetime) -> None:
    """Write hourly counts in the current real CoM schema."""
    path = SEEDS_DIR / "raw_pedestrian_counts.csv"
    rows_written = 0

    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "id", "location_id", "sensing_date", "hourday",
            "direction_1", "direction_2", "pedestriancount",
            "sensor_name", "location",
        ])

        for s in SENSORS:
            (loc_id, _desc, name, install, _note, _loc_type,
             _status, _d1, _d2, lat, lon) = s
            install_dt = datetime.strptime(install, "%Y-%m-%d")
            location_text = f"{lat}, {lon}"

            cur = max(start, install_dt)
            while cur < end:
                total = hourly_total_count(loc_id, cur)
                d1, d2 = split_count(total)
                # ID format: loc_id + YYYYMMDD + hh  (BIGINT)
                row_id = int(f"{loc_id}{cur.strftime('%Y%m%d')}{cur.hour:02d}")
                w.writerow([
                    row_id,
                    loc_id,
                    cur.strftime("%Y-%m-%d"),
                    cur.hour,
                    d1, d2, total,
                    name,
                    location_text,
                ])
                rows_written += 1
                cur += timedelta(hours=1)
    print(f"Wrote {path} ({rows_written:,} rows)")


if __name__ == "__main__":
    # Small dev dataset: 4 windows so dbt has something interesting without seeding gigabytes.
    # Same dev-pattern as the original: pre-COVID-era, lockdown-era, recovery, recent.
    # NOTE: dim_dates' covid_period categorisation expects these date ranges, so we choose
    # representative slices that exercise each category.
    write_sensor_locations()

    # Combined windows
    path = SEEDS_DIR / "raw_pedestrian_counts.csv"
    rows_written = 0
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "id", "location_id", "sensing_date", "hourday",
            "direction_1", "direction_2", "pedestriancount",
            "sensor_name", "location",
        ])
        for win_start, win_end in [
            (datetime(2024, 6, 1), datetime(2024, 7, 1)),    # Post-COVID winter
            (datetime(2025, 1, 1), datetime(2025, 2, 1)),    # Post-COVID summer
            (datetime(2025, 6, 1), datetime(2025, 7, 1)),    # Post-COVID winter
            (datetime(2026, 1, 1), datetime(2026, 2, 1)),    # Most recent
        ]:
            for s in SENSORS:
                (loc_id, _desc, name, install, _note, _loc_type,
                 _status, _d1, _d2, lat, lon) = s
                install_dt = datetime.strptime(install, "%Y-%m-%d")
                location_text = f"{lat}, {lon}"

                cur = max(win_start, install_dt)
                while cur < win_end:
                    total = hourly_total_count(loc_id, cur)
                    d1, d2 = split_count(total)
                    row_id = int(f"{loc_id}{cur.strftime('%Y%m%d')}{cur.hour:02d}")
                    w.writerow([
                        row_id,
                        loc_id,
                        cur.strftime("%Y-%m-%d"),
                        cur.hour,
                        d1, d2, total,
                        name,
                        location_text,
                    ])
                    rows_written += 1
                    cur += timedelta(hours=1)
    print(f"Wrote {path} ({rows_written:,} rows)")
