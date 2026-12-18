-- Fact: day-ahead wholesale price at interval grain (hour / 15-min).

select
    market_code,
    interval_start_ts,
    price_date,
    year_month,
    price_eur_mwh,
    license as source_license,
    loaded_at
from {{ ref('int_wholesale_prices_enriched') }}
