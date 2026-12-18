-- Fact: household electricity prices (Eurostat nrg_pc_204).
-- Default headline cut is applied in the dashboard; store all bands/tax/currency.

select
    country_code,
    time_period,
    consumption_band,
    tax_level,
    currency,
    price_per_kwh,
    dataset_code,
    loaded_at
from {{ ref('stg_eurostat__nrg_pc_204_obs') }}
