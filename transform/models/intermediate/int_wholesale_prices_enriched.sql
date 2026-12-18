-- Add Berlin calendar day / month keys to interval prices.

select
    bidding_zone as market_code,
    interval_start_ts,
    date(interval_start_ts, 'Europe/Berlin') as price_date,
    format_date('%Y-%m', date(interval_start_ts, 'Europe/Berlin')) as year_month,
    price_eur_mwh,
    license,
    relative_path,
    loaded_at
from {{ ref('stg_energy_charts__price') }}
