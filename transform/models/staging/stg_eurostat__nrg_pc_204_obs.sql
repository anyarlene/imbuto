-- Flattened household electricity price observations (one row per JSON-stat cell).

select
    dataset_code,
    freq,
    siec,
    nrg_cons as consumption_band,
    unit,
    tax as tax_level,
    currency,
    geo as country_code,
    time_period,
    price_per_kwh,
    relative_path,
    loaded_at
from {{ source('raw', 'eurostat_nrg_pc_204_obs') }}
where price_per_kwh is not null
