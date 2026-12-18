-- Conformed country dimension (v1 allowlist: DE).

select
    country_code,
    country_name
from unnest([
    struct('DE' as country_code, 'Germany' as country_name)
]) as c
