-- busiest_locations.sql
--
-- Question answered: which sensor locations record the most pedestrians?
-- Filtered to recent data only (post-COVID baseline) so the ranking
-- reflects current activity, not historical patterns.

with hourly as (
    select * from {{ ref('fct_hourly_counts') }}
),

sensors as (
    select * from {{ ref('dim_sensors') }}
),

dates as (
    select * from {{ ref('dim_dates') }}
),

aggregated as (
    select
        s.sensor_id,
        s.sensor_name,
        s.sensor_description,
        s.latitude,
        s.longitude,
        s.sensor_status,
        sum(h.pedestrian_count)                              as total_pedestrians,
        avg(h.pedestrian_count)                              as avg_hourly_count,
        count(*)                                             as hours_observed
    from hourly h
    join sensors s on h.sensor_id = s.sensor_id
    join dates d on h.date_day = d.date_day
    where d.covid_period in ('Post-COVID', 'Late Recovery')
    group by s.sensor_id, s.sensor_name, s.sensor_description,
             s.latitude, s.longitude, s.sensor_status
)

select
    sensor_id,
    sensor_name,
    sensor_description,
    sensor_status,
    latitude,
    longitude,
    total_pedestrians,
    round(avg_hourly_count, 1) as avg_hourly_count,
    hours_observed,
    row_number() over (order by total_pedestrians desc) as volume_rank
from aggregated
order by total_pedestrians desc
