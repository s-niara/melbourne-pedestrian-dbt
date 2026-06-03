-- fct_hourly_counts.sql
--
-- Fact table for the analytics warehouse. One row per (sensor, hour).
-- This is the star-schema fact table that joins to dim_sensors and
-- dim_dates.
--
-- Grain: hourly observation per sensor.
-- Foreign keys: sensor_id -> dim_sensors.sensor_id
--               date_day  -> dim_dates.date_day
--
-- Primary key: row_uid (a proper surrogate built in staging because the
-- source-supplied `id` is not unique — see stg_pedestrian_counts.sql for
-- the explanation).

with counts as (
    select * from {{ ref('stg_pedestrian_counts') }}
)

select
    row_uid,
    source_row_id,
    counted_at,
    date_day,
    count_hour_of_day                                        as hour_of_day,
    sensor_id,
    pedestrian_count,
    direction_1_count,
    direction_2_count
from counts
