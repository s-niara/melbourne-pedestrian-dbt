-- stg_sensor_locations.sql
--
-- Staging model: cleans and renames the sensor master data.
-- One row per sensor device.

with source as (
    select * from {{ source('raw', 'raw_sensor_locations') }}
),

renamed as (
    select
        sensor_id,
        sensor_description,
        sensor_name,
        cast(installation_date as date)                            as installation_date,
        nullif(trim(note), '')                                     as installation_note,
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
