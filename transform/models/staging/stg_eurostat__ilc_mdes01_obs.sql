-- Flattened inability-to-keep-warm observations.

select
    dataset_code,
    'ilc_mdes01' as indicator_code,
    'inability_keep_home_warm' as indicator_name,
    freq,
    hhcomp as household_composition,
    rskpovth as poverty_status,
    unit,
    geo as country_code,
    time_period,
    share_pct,
    relative_path,
    loaded_at
from {{ source('raw', 'eurostat_ilc_mdes01_obs') }}
where share_pct is not null
