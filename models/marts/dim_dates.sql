-- dim_dates.sql
--
-- Date dimension. One row per calendar date that appears in the
-- pedestrian counts data. Includes common date attributes plus
-- COVID-period categorisation specific to Melbourne.
--
-- Lockdown windows below are sourced from Victorian government
-- public health orders and reflect the major restriction periods
-- that affected pedestrian activity in the CBD.

with date_spine as (
    select distinct
        cast(counted_at as date) as date_day
    from {{ ref('stg_pedestrian_counts') }}
),

enriched as (
    select
        date_day,
        extract(year from date_day)                          as year,
        extract(month from date_day)                         as month,
        extract(day from date_day)                           as day_of_month,
        extract(quarter from date_day)                       as quarter,
        extract(dow from date_day)                           as day_of_week_num,
        dayname(date_day)                                    as day_of_week_name,
        case when extract(dow from date_day) in (0, 6)
             then true else false end                        as is_weekend,
        monthname(date_day)                                  as month_name,

        -- Melbourne COVID lockdown periods (high level)
        case
            when date_day between date '2020-03-22' and date '2020-06-01' then 'Lockdown 1'
            when date_day between date '2020-07-09' and date '2020-10-28' then 'Lockdown 2 (Stage 4)'
            when date_day between date '2021-02-12' and date '2021-02-17' then 'Lockdown 3 (Snap)'
            when date_day between date '2021-05-27' and date '2021-06-10' then 'Lockdown 4'
            when date_day between date '2021-07-15' and date '2021-07-27' then 'Lockdown 5'
            when date_day between date '2021-08-05' and date '2021-10-21' then 'Lockdown 6 (Long)'
            when date_day between date '2021-10-22' and date '2022-02-25' then 'Recovery'
            when date_day between date '2022-02-26' and date '2023-06-30' then 'Late Recovery'
            when date_day >= date '2023-07-01' then 'Post-COVID'
            else 'Pre-COVID'
        end                                                  as covid_period,

        case
            when date_day between date '2020-03-22' and date '2022-02-25'
            then true else false
        end                                                  as is_pandemic_restricted
    from date_spine
)

select * from enriched
