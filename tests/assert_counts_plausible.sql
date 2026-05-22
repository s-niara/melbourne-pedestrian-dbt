-- assert_counts_plausible.sql
--
-- Singular data test. Fails if any sensor records a count > 50,000 in a
-- single hour, which is implausible — the busiest Melbourne sensor on
-- record has rarely exceeded ~12,000 in an hour. A count above this
-- threshold suggests a sensor malfunction or data ingestion error.
--
-- dbt expects this query to return ZERO rows on a healthy build.

select
    count_id,
    counted_at,
    sensor_id,
    pedestrian_count
from {{ ref('fct_hourly_counts') }}
where pedestrian_count > 50000
