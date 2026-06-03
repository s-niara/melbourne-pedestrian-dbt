-- stg_sensor_locations.sql
--
-- Staging model: cleans and renames the sensor master data.
-- One row per sensor device.
--
-- NOTE: The CoM API uses `location_id` as the sensor identifier in its
-- current schema. Internally to this project, we expose it as `sensor_id`
-- in all downstream models — that name is more semantically meaningful
-- (the entity being counted is a sensor, even though the source calls it
-- a location_id). This rename happens here in staging, isolating the
-- naming change so downstream models don't need to know about it.

with source as (
    select * from {{ source('raw', 'raw_sensor_locations') }}
),

renamed as (
    select
        location_id                                                as sensor_id,
        sensor_description,
        sensor_name,
        cast(installation_date as date)                            as installation_date,
        nullif(trim(note), '')                                     as installation_note,
        location_type,
        direction_1,
        direction_2,
        latitude,
        longitude,
        case status
            when 'A' then 'active'
            when 'R' then 'removed'
            else 'unknown'
        end                                                        as sensor_status
    from source
)

select * from renamed
