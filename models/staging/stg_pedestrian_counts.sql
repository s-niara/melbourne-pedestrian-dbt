-- stg_pedestrian_counts.sql
--
-- Staging model: cleans and renames columns from the raw hourly counts seed.
-- One row per (sensor, hour). No business logic here — that lives in marts.
--
-- Source columns use mixed-case PascalCase from the City of Melbourne API.
-- We standardise to snake_case and parse the Date_Time string into a
-- proper timestamp.

with source as (
    select * from {{ source('raw', 'raw_pedestrian_counts') }}
),

renamed as (
    select
        "ID"                                                       as count_id,
        cast(strptime("Date_Time", '%d/%m/%Y %H:%M:%S') as timestamp) as counted_at,
        "Year"                                                     as count_year,
        "Month"                                                    as count_month_name,
        "Mdate"                                                    as count_day_of_month,
        "Day"                                                      as count_day_name,
        "Time"                                                     as count_hour_of_day,
        "Sensor_ID"                                                as sensor_id,
        "Sensor_Name"                                              as sensor_name,
        "Hourly_Counts"                                            as pedestrian_count
    from source
)

select * from renamed
