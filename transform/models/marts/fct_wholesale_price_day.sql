-- Fact: daily wholesale aggregates (Berlin calendar day).

select
    market_code,
    price_date,
    avg(price_eur_mwh) as avg_price_eur_mwh,
    min(price_eur_mwh) as min_price_eur_mwh,
    max(price_eur_mwh) as max_price_eur_mwh,
    max(price_eur_mwh) - min(price_eur_mwh) as price_range_eur_mwh,
    stddev_samp(price_eur_mwh) as stdev_price_eur_mwh,
    count(*) as n_intervals
from {{ ref('int_wholesale_prices_enriched') }}
group by 1, 2
