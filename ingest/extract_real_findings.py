"""
extract_real_findings.py

Surfaces the actual numbers from the warehouse for use in the README's
Findings section. Run after `make fresh` against real (merged) data.
"""
import duckdb
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "warehouse.duckdb"

if not DB_PATH.exists():
    print(f"ERROR: {DB_PATH} not found. Run `make fresh` first.")
    raise SystemExit(1)

conn = duckdb.connect(str(DB_PATH), read_only=True)

print("=" * 70)
print("WAREHOUSE OVERVIEW")
print("=" * 70)
sensors = conn.execute("SELECT COUNT(*) FROM main_marts.dim_sensors").fetchone()[0]
active = conn.execute("SELECT COUNT(*) FROM main_marts.dim_sensors WHERE sensor_status='active'").fetchone()[0]
removed = conn.execute("SELECT COUNT(*) FROM main_marts.dim_sensors WHERE sensor_status='removed'").fetchone()[0]
facts = conn.execute("SELECT COUNT(*) FROM main_marts.fct_hourly_counts").fetchone()[0]
date_range = conn.execute("SELECT MIN(date_day), MAX(date_day) FROM main_marts.fct_hourly_counts").fetchone()
print(f"Total sensors:     {sensors}")
print(f"Active:            {active}")
print(f"Removed:           {removed}")
print(f"Total fact rows:   {facts:,}")
print(f"Date range:        {date_range[0]} to {date_range[1]}")

# Show row distribution across the historical/current divide
print()
print("Coverage breakdown:")
breakdown = conn.execute("""
    SELECT
      CASE
        WHEN date_day < DATE '2020-05-01' THEN 'Historical (Zenodo, 2009-2020)'
        WHEN date_day >= DATE '2024-06-01' THEN 'Current (CoM API, 2024+)'
        ELSE 'Gap (no public data)'
      END as source_window,
      MIN(date_day) as earliest,
      MAX(date_day) as latest,
      COUNT(*) as rows
    FROM main_marts.fct_hourly_counts
    GROUP BY 1
    ORDER BY MIN(date_day)
""").fetchall()
for r in breakdown:
    print(f"  {r[0]:35s} {r[1]} to {r[2]}  ({r[3]:,} rows)")

print()
print("=" * 70)
print("COVID IMPACT - actual numbers from real data")
print("=" * 70)
rows = conn.execute("SELECT * FROM main_analytics.covid_impact").fetchall()
if rows:
    print(f"  {'covid_period':25s} {'days':>5s} {'daily_avg':>15s} {'index':>8s}")
    for r in rows:
        idx = f"{r[4]:.1f}%" if r[4] is not None else "N/A"
        print(f"  {r[0]:25s} {r[1]:>5,} {r[3]:>15,.0f} {idx:>8s}")
else:
    print("  (covid_impact table is empty)")

print()
print("=" * 70)
print("BUSIEST LOCATIONS - top 10 (Post-COVID + Late Recovery)")
print("=" * 70)
rows = conn.execute("""
    SELECT volume_rank, sensor_name, sensor_description,
           total_pedestrians, avg_hourly_count, sensor_status
    FROM main_analytics.busiest_locations
    ORDER BY volume_rank
    LIMIT 10
""").fetchall()
for r in rows:
    label = (r[2] or r[1] or "Unknown")[:40]
    print(f"  #{r[0]:2d}  {label:40s}  total={r[3]:>14,}  avg/hr={r[4]:>7,.0f}  status={r[5]}")

print()
print("=" * 70)
print("HOURLY PATTERNS - top sensor by recent volume")
print("=" * 70)
top_sensor = conn.execute("""
    SELECT sensor_name FROM main_analytics.busiest_locations
    ORDER BY volume_rank LIMIT 1
""").fetchone()
if top_sensor:
    print(f"  Showing patterns for: {top_sensor[0]}")
    print()
    rows = conn.execute("""
        SELECT hour_of_day, day_type, avg_count
        FROM main_analytics.hourly_patterns
        WHERE sensor_name = ?
        ORDER BY day_type, hour_of_day
    """, [top_sensor[0]]).fetchall()
    print(f"  {'hour':>5s}  {'day_type':>10s}  {'avg_count':>10s}")
    for r in rows:
        print(f"  {r[0]:>5d}  {r[1]:>10s}  {r[2]:>10,.0f}")

print()
print("=" * 70)
print("DIRECTIONAL FLOW (current data only - historical had no directions)")
print("=" * 70)
rows = conn.execute("""
    SELECT
        COUNT(*) FILTER (WHERE direction_1_count IS NOT NULL) as rows_with_directions,
        COUNT(*) FILTER (WHERE direction_1_count IS NULL) as rows_without_directions,
        SUM(direction_1_count) as total_d1,
        SUM(direction_2_count) as total_d2,
        SUM(pedestrian_count) FILTER (WHERE direction_1_count IS NOT NULL) as total_with_directions
    FROM main_marts.fct_hourly_counts
""").fetchone()
print(f"  Rows with directional data:    {rows[0]:>15,}")
print(f"  Rows without (historical):     {rows[1]:>15,}")
if rows[2] is not None:
    print(f"  Direction 1 total:             {rows[2]:>15,}")
    print(f"  Direction 2 total:             {rows[3]:>15,}")
    print(f"  Pedestrian total (with dirs):  {rows[4]:>15,}")
    print(f"  Consistency d1+d2 = total?     {rows[2] + rows[3] == rows[4]}")

print()
print("Copy the numbers above into the README's findings section.")
