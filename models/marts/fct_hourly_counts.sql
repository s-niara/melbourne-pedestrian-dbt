-- fct_hourly_counts.sql
--
-- Fact table for the analytics warehouse. One row per (sensor, hour).
-- This is the star-schema fact table that joins to dim_sensors and
-- dim_dates.
--
-- Grain: hourly observation per sensor.
-- Foreign keys: sensor_id -> dim_sensors.sensor_id
--               date_day  -> dim_dates.date_day

with counts as (
    select * from {{ ref('stg_pedestrian_counts') }}
)

select
    count_id,
    counted_at,
    cast(counted_at as date)                                 as date_day,
    count_hour_of_day                                        as hour_of_day,
    sensor_id,
    pedestrian_count
from counts
