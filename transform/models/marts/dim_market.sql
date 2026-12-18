-- Electricity bidding-zone / market dimension.

select
    market_code,
    market_name,
    primary_country_code
from unnest([
    struct(
        'DE-LU' as market_code,
        'Germany–Luxembourg bidding zone' as market_name,
        'DE' as primary_country_code
    )
]) as m
