"""
Generate synthetic pedestrian count data matching the real
City of Melbourne schema, for development and CI use.

The REAL data is downloaded via ingest/download_data.py from
https://data.melbourne.vic.gov.au

This script produces small, deterministic seed files that match
the real schema exactly, so the dbt project compiles and runs
even before the real data is downloaded.
"""
from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

SEEDS_DIR = Path(__file__).parent.parent / "seeds"
SEEDS_DIR.mkdir(exist_ok=True, parents=True)

random.seed(42)

# A small, realistic set of sensors drawn from the real CoM network.
SENSORS = [
    # (id, name, description, lat, lon, status, install_date, dir_1, dir_2, note)
    (1, "Bourke Street Mall (North)", "Bourke St Mall (North)", -37.8136, 144.9631, "A", "2009-03-23", "East", "West", ""),
    (2, "Bourke Street Mall (South)", "Bourke St Mall (South)", -37.8137, 144.9633, "A", "2009-03-23", "East", "West", ""),
    (4, "Town Hall (West)", "Town Hall (West)", -37.8148, 144.9667, "A", "2009-03-23", "North", "South", ""),
    (9, "Southern Cross Station", "Southern Cross Station", -37.8183, 144.9525, "A", "2009-03-25", "East", "West", ""),
    (13, "Flagstaff Station", "Flagstaff Station", -37.8123, 144.9554, "A", "2013-01-15", "North", "South", ""),
    (15, "State Library", "State Library", -37.8101, 144.9648, "A", "2013-01-20", "North", "South", ""),
    (18, "Collins Place (South)", "Collins Place (South)", -37.8141, 144.9712, "A", "2013-04-04", "East", "West", ""),
    (24, "Spencer St-Collins St (North)", "Spencer/Collins (N)", -37.8189, 144.9534, "A", "2014-08-13", "East", "West", ""),
    (39, "Alfred Place", "Alfred Place", -37.8128, 144.9712, "A", "2017-12-04", "North", "South", ""),
    (40, "Lonsdale St-Spring St (West)", "Lonsdale/Spring (W)", -37.8108, 144.9722, "A", "2017-12-04", "East", "West", ""),
    (43, "Melbourne Central", "Melbourne Central", -37.8104, 144.9636, "A", "2009-03-25", "East", "West", ""),
    (57, "Bourke St Bridge", "Bourke St Bridge", -37.8175, 144.9519, "R", "2018-06-12", "East", "West", "Removed Jun 2023 - construction"),
    (66, "Lygon St (East)", "Lygon St (East)", -37.7995, 144.9676, "A", "2019-08-30", "North", "South", ""),
    (78, "QV Market - Elizabeth St (West)", "QV Market - Elizabeth St (W)", -37.8071, 144.9572, "A", "2020-11-10", "North", "South", ""),
    (88, "Russell St", "Russell St", -37.8128, 144.9676, "A", "2021-07-15", "East", "West", ""),
]

# Sensor activity patterns - sensors don't all behave the same
# (typical_weekday_peak, typical_weekend_peak, character)
SENSOR_PROFILES = {
    1: (3500, 4200, "shopping"),       # Bourke Mall - higher on weekends
    2: (3300, 4000, "shopping"),
    4: (4500, 2200, "commuter"),       # Town Hall - commuter heavy
    9: (5000, 1500, "commuter"),       # Southern Cross - heavy commuter
    13: (3200, 800, "commuter"),        # Flagstaff
    15: (1800, 2400, "leisure"),       # State Library
    18: (2200, 900, "commuter"),
    24: (2800, 1100, "commuter"),
    39: (1400, 1600, "leisure"),
    40: (1900, 1200, "mixed"),
    43: (3800, 4500, "shopping"),       # Melbourne Central - shopping
    57: (2100, 1300, "commuter"),      # Active before removal
    66: (900, 1100, "neighbourhood"),
    78: (1200, 2200, "shopping"),
    88: (1700, 1400, "mixed"),
}


def write_sensor_locations() -> None:
    """Match real CoM sensor_locations schema."""
    path = SEEDS_DIR / "raw_sensor_locations.csv"
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "sensor_id", "sensor_description", "sensor_name",
            "installation_date", "note", "direction_1", "direction_2",
            "latitude", "longitude", "location", "status",
        ])
        for s in SENSORS:
            sid, name, desc, lat, lon, status, install, d1, d2, note = s
            location = f"({lat}, {lon})"
            w.writerow([sid, desc, name, install, note, d1, d2, lat, lon, location, status])
    print(f"Wrote {path} ({len(SENSORS)} sensors)")


def hourly_count(sensor_id: int, dt: datetime) -> int:
    """Plausible synthetic count for a (sensor, datetime)."""
    profile = SENSOR_PROFILES.get(sensor_id, (1500, 1500, "mixed"))
    weekday_peak, weekend_peak, character = profile

    is_weekend = dt.weekday() >= 5
    base_peak = weekend_peak if is_weekend else weekday_peak
    hour = dt.hour

    # Hourly multiplier shape (24 values, peak around 12 / 17)
    if character == "commuter":
        # Strong morning + evening peaks on weekdays, much smaller on weekends
        shape = [0.02, 0.01, 0.005, 0.005, 0.01, 0.05, 0.20, 0.60, 0.95, 0.65, 0.45, 0.55,
                 0.65, 0.55, 0.50, 0.55, 0.75, 1.00, 0.80, 0.45, 0.30, 0.20, 0.12, 0.06]
    elif character == "shopping":
        shape = [0.02, 0.01, 0.01, 0.01, 0.01, 0.02, 0.05, 0.10, 0.25, 0.55, 0.80, 0.95,
                 1.00, 0.95, 0.90, 0.85, 0.80, 0.75, 0.60, 0.45, 0.30, 0.20, 0.12, 0.06]
    elif character == "leisure":
        shape = [0.03, 0.02, 0.01, 0.01, 0.02, 0.03, 0.08, 0.20, 0.40, 0.60, 0.75, 0.85,
                 0.95, 1.00, 0.95, 0.90, 0.85, 0.75, 0.65, 0.50, 0.40, 0.30, 0.20, 0.10]
    else:  # mixed / neighbourhood
        shape = [0.03, 0.02, 0.01, 0.01, 0.02, 0.05, 0.12, 0.30, 0.55, 0.65, 0.70, 0.80,
                 0.85, 0.80, 0.75, 0.78, 0.85, 0.90, 0.75, 0.55, 0.40, 0.28, 0.18, 0.08]

    multiplier = shape[hour]

    # COVID effect: large drop in counts during Melbourne lockdown windows
    covid_factor = 1.0
    if datetime(2020, 3, 22) <= dt <= datetime(2020, 6, 1):
        covid_factor = 0.15  # First lockdown
    elif datetime(2020, 7, 9) <= dt <= datetime(2020, 10, 28):
        covid_factor = 0.10  # Second wave (stage 4)
    elif datetime(2021, 2, 12) <= dt <= datetime(2021, 2, 17):
        covid_factor = 0.20  # Snap lockdown
    elif datetime(2021, 5, 27) <= dt <= datetime(2021, 6, 10):
        covid_factor = 0.20
    elif datetime(2021, 7, 15) <= dt <= datetime(2021, 7, 27):
        covid_factor = 0.20
    elif datetime(2021, 8, 5) <= dt <= datetime(2021, 10, 21):
        covid_factor = 0.10  # Long lockdown
    elif datetime(2021, 10, 22) <= dt <= datetime(2022, 2, 25):
        covid_factor = 0.55  # Partial recovery
    elif datetime(2022, 2, 26) <= dt <= datetime(2023, 6, 30):
        covid_factor = 0.75  # Slow recovery
    elif dt > datetime(2023, 7, 1):
        covid_factor = 0.92  # Near-normal

    # Seasonal modifier - winter slightly lower
    season_factor = 1.0
    if dt.month in (6, 7, 8):
        season_factor = 0.85
    elif dt.month in (12, 1):
        season_factor = 1.10  # Summer/Xmas peak

    # A bit of noise
    noise = random.uniform(0.85, 1.15)

    raw = base_peak * multiplier * covid_factor * season_factor * noise
    return max(0, int(raw))


def write_hourly_counts(start: datetime, end: datetime) -> None:
    """Match real CoM hourly-counts schema."""
    path = SEEDS_DIR / "raw_pedestrian_counts.csv"
    days_old = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    month_names = ["", "January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November", "December"]

    rows_written = 0
    next_id = 1
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "ID", "Date_Time", "Year", "Month", "Mdate",
            "Day", "Time", "Sensor_ID", "Sensor_Name", "Hourly_Counts",
        ])

        for sid, name, desc, *_rest in SENSORS:
            install_date = next(s[6] for s in SENSORS if s[0] == sid)
            install_dt = datetime.strptime(install_date, "%Y-%m-%d")
            status = next(s[5] for s in SENSORS if s[0] == sid)

            cur = max(start, install_dt)
            end_for_sensor = end
            if sid == 57:  # Sensor was removed Jun 2023
                end_for_sensor = min(end, datetime(2023, 6, 15))

            while cur < end_for_sensor:
                count = hourly_count(sid, cur)
                w.writerow([
                    next_id,
                    cur.strftime("%d/%m/%Y %H:%M:%S %p").replace(" 00:00:00 ", " 12:00:00 "),
                    cur.year,
                    month_names[cur.month],
                    cur.day,
                    cur.strftime("%A"),
                    cur.hour,
                    sid,
                    desc,
                    count,
                ])
                rows_written += 1
                next_id += 1
                cur += timedelta(hours=1)
    print(f"Wrote {path} ({rows_written:,} rows)")


if __name__ == "__main__":
    # Small dev dataset: 4 distinct windows so dbt has something interesting to model
    # without seeding gigabytes. Covers pre-COVID, lockdown, recovery, recent.
    windows = [
        (datetime(2019, 6, 1), datetime(2019, 7, 1)),    # Pre-COVID winter
        (datetime(2020, 4, 1), datetime(2020, 5, 1)),    # First lockdown
        (datetime(2022, 6, 1), datetime(2022, 7, 1)),    # Recovery
        (datetime(2024, 6, 1), datetime(2024, 7, 1)),    # Recent
    ]
    # Concatenate windows by writing once across all
    import io
    write_sensor_locations()

    # Write one combined hourly file across the windows
    path = SEEDS_DIR / "raw_pedestrian_counts.csv"
    days_old = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    month_names = ["", "January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November", "December"]
    rows_written = 0
    next_id = 1
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "ID", "Date_Time", "Year", "Month", "Mdate",
            "Day", "Time", "Sensor_ID", "Sensor_Name", "Hourly_Counts",
        ])
        for win_start, win_end in windows:
            for s in SENSORS:
                sid, _name, desc, *_rest = s
                install_date = s[6]
                status = s[5]
                install_dt = datetime.strptime(install_date, "%Y-%m-%d")

                cur = max(win_start, install_dt)
                end_for_sensor = win_end
                if sid == 57:
                    end_for_sensor = min(win_end, datetime(2023, 6, 15))

                while cur < end_for_sensor:
                    count = hourly_count(sid, cur)
                    w.writerow([
                        next_id,
                        cur.strftime("%d/%m/%Y %H:%M:%S"),
                        cur.year,
                        month_names[cur.month],
                        cur.day,
                        cur.strftime("%A"),
                        cur.hour,
                        sid,
                        desc,
                        count,
                    ])
                    rows_written += 1
                    next_id += 1
                    cur += timedelta(hours=1)
    print(f"Wrote {path} ({rows_written:,} rows)")
