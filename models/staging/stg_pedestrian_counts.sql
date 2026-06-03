-- stg_pedestrian_counts.sql
--
-- Staging model: cleans the hourly pedestrian counts.
-- One row per (sensor, hour).
--
-- SCHEMA CHANGE NOTE: The CoM API was updated to publish a new schema that:
--   - Renames Sensor_ID -> location_id          (we rename back to sensor_id)
--   - Replaces Date_Time/Time with sensing_date + hourday columns
--   - Replaces Hourly_Counts with pedestriancount + adds direction_1, direction_2
--   - Drops Year/Month/Mdate/Day (we derive them here)
--
-- DATA QUALITY NOTE: The source's `id` column is NOT actually unique across
-- the dataset. It is constructed by concatenating location_id + hour + date
-- as strings without zero-padding, which causes collisions. For example,
-- location_id=3 + hour=19 + date=2025-12-27 produces the same string ("31920251227")
-- as location_id=31 + hour=9 + date=2025-12-27. ~74,000 rows out of 1.59M are
-- affected. We preserve the source id as `source_row_id` for traceability
-- but build our own `row_uid` surrogate key for downstream uniqueness.

with source as (
    select * from {{ source('raw', 'raw_pedestrian_counts') }}
),

renamed as (
    select
        -- Proper surrogate key. Guaranteed unique per (sensor, date, hour) triple.
        md5(
            cast(location_id   as varchar) || '_' ||
            cast(sensing_date  as varchar) || '_' ||
            cast(hourday       as varchar)
        )                                                          as row_uid,

        -- Original source id kept for traceability. NOT unique — see header note.
        id                                                         as source_row_id,

        cast(sensing_date as date) + interval (hourday) hour        as counted_at,
        cast(sensing_date as date)                                  as date_day,
        hourday                                                    as count_hour_of_day,
        location_id                                                as sensor_id,
        direction_1                                                as direction_1_count,
        direction_2                                                as direction_2_count,
        pedestriancount                                            as pedestrian_count
    from source
)

select * from renamed
