-- Fact: energy-poverty indicators (ilc_mdes01 + ilc_mdes07).
-- Headline cut: TOTAL household composition + TOTAL poverty status.

with unioned as (
    select
        country_code,
        time_period,
        indicator_code,
        indicator_name,
        household_composition,
        poverty_status,
        share_pct,
        dataset_code,
        loaded_at
    from {{ ref('stg_eurostat__ilc_mdes01_obs') }}

    union all

    select
        country_code,
        time_period,
        indicator_code,
        indicator_name,
        household_composition,
        poverty_status,
        share_pct,
        dataset_code,
        loaded_at
    from {{ ref('stg_eurostat__ilc_mdes07_obs') }}
)

select *
from unioned
