-- hourly_patterns.sql
--
-- Question answered: how does pedestrian activity differ by hour-of-day
-- and weekday-vs-weekend? Useful for distinguishing commuter sensors
-- from leisure/shopping sensors.
--
-- Restricted to Post-COVID data so patterns reflect current behaviour.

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
        h.hour_of_day,
        case when d.is_weekend then 'Weekend' else 'Weekday' end as day_type,
        s.sensor_name,
        avg(h.pedestrian_count)                              as avg_count,
        median(h.pedestrian_count)                           as median_count,
        count(*)                                             as observation_count
    from hourly h
    join sensors s on h.sensor_id = s.sensor_id
    join dates d on h.date_day = d.date_day
    where d.covid_period in ('Post-COVID', 'Late Recovery')
    group by h.hour_of_day, d.is_weekend, s.sensor_name
)

select
    hour_of_day,
    day_type,
    sensor_name,
    round(avg_count, 1) as avg_count,
    median_count,
    observation_count
from aggregated
order by sensor_name, day_type, hour_of_day
