-- Flatten Energy-Charts bronze payloads into one row per price interval.
-- Grain: bidding_zone × interval_start_ts

with src as (
    select *
    from {{ source('raw', 'energy_charts_price') }}
),

exploded as (
    select
        s.bidding_zone,
        s.license,
        s.relative_path,
        s.gcs_uri,
        s.loaded_at,
        json_value(point, '$.timestamp') as interval_start_ts_raw,
        safe_cast(json_value(point, '$.values.day_ahead_price') as float64) as price_eur_mwh
    from src as s,
    unnest(json_query_array(s.payload, '$.data')) as point
)

select
    bidding_zone,
    timestamp(interval_start_ts_raw) as interval_start_ts,
    price_eur_mwh,
    license,
    relative_path,
    gcs_uri,
    loaded_at
from exploded
where interval_start_ts_raw is not null
-- Prefer the newest bronze file if overlapping chunks were loaded
qualify row_number() over (
    partition by bidding_zone, timestamp(interval_start_ts_raw)
    order by loaded_at desc
) = 1
