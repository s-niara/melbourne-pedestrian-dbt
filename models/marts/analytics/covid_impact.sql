-- covid_impact.sql
--
-- Question answered: how did each COVID period affect overall pedestrian
-- activity in the Melbourne CBD?
--
-- Aggregates total pedestrian counts by covid_period and computes an
-- index relative to the Pre-COVID baseline so the recovery curve is
-- legible at a glance.

with hourly as (
    select * from {{ ref('fct_hourly_counts') }}
),

dates as (
    select * from {{ ref('dim_dates') }}
),

per_period as (
    select
        d.covid_period,
        count(distinct d.date_day)                          as days_in_period,
        sum(h.pedestrian_count)                             as total_pedestrians,
        avg(h.pedestrian_count)                             as avg_per_sensor_hour,
        sum(h.pedestrian_count) / count(distinct d.date_day) as avg_daily_pedestrians
    from hourly h
    join dates d on h.date_day = d.date_day
    group by d.covid_period
),

baseline as (
    select avg_daily_pedestrians as baseline_daily
    from per_period
    where covid_period = 'Pre-COVID'
)

select
    p.covid_period,
    p.days_in_period,
    p.total_pedestrians,
    p.avg_daily_pedestrians,
    case
        when b.baseline_daily > 0
        then round(p.avg_daily_pedestrians / b.baseline_daily * 100, 1)
        else null
    end as index_vs_pre_covid_pct
from per_period p
cross join baseline b
order by
    case p.covid_period
        when 'Pre-COVID'             then 0
        when 'Lockdown 1'            then 1
        when 'Lockdown 2 (Stage 4)'  then 2
        when 'Lockdown 3 (Snap)'     then 3
        when 'Lockdown 4'            then 4
        when 'Lockdown 5'            then 5
        when 'Lockdown 6 (Long)'     then 6
        when 'Recovery'              then 7
        when 'Late Recovery'         then 8
        when 'Post-COVID'            then 9
        else 99
    end
