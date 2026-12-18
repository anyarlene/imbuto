-- Fact: monthly wholesale aggregates + volatility (stdev of intervals).

select
    market_code,
    year_month,
    avg(price_eur_mwh) as avg_price_eur_mwh,
    min(price_eur_mwh) as min_price_eur_mwh,
    max(price_eur_mwh) as max_price_eur_mwh,
    stddev_samp(price_eur_mwh) as volatility_stdev_eur_mwh,
    count(*) as n_intervals,
    count(distinct price_date) as n_days
from {{ ref('int_wholesale_prices_enriched') }}
group by 1, 2
