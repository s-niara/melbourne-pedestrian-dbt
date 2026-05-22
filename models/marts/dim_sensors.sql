-- dim_sensors.sql
--
-- Sensor dimension table. One row per sensor device.
-- This is the master record of every counter ever deployed across
-- the City of Melbourne network.
--
-- Joins to fct_hourly_counts on sensor_id.

with sensors as (
    select * from {{ ref('stg_sensor_locations') }}
),

enriched as (
    select
        sensor_id,
        sensor_name,
        sensor_description,
        installation_date,
        sensor_status,
        installation_note,
        direction_1,
        direction_2,
        latitude,
        longitude,

        -- Convenience flags
        case when sensor_status = 'active' then true else false end as is_active,

        -- Tenure in days (as of today) — useful for SCD-style analysis
        date_diff(
            'day',
            installation_date,
            current_date
        ) as days_since_installation

    from sensors
)

select * from enriched
