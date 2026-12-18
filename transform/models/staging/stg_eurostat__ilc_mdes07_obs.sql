-- Flattened utility-bill arrears observations.

select
    dataset_code,
    'ilc_mdes07' as indicator_code,
    'utility_bill_arrears' as indicator_name,
    freq,
    hhcomp as household_composition,
    rskpovth as poverty_status,
    unit,
    geo as country_code,
    time_period,
    share_pct,
    relative_path,
    loaded_at
from {{ source('raw', 'eurostat_ilc_mdes07_obs') }}
where share_pct is not null
