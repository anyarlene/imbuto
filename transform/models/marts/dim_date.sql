-- Date dimension spanning observed wholesale dates (extend as history grows).

with bounds as (
    select
        min(price_date) as min_d,
        max(price_date) as max_d
    from {{ ref('int_wholesale_prices_enriched') }}
),

spine as (
    select d as date_day
    from bounds,
    unnest(generate_date_array(min_d, max_d)) as d
)

select
    date_day,
    extract(year from date_day) as year,
    extract(month from date_day) as month,
    extract(day from date_day) as day,
    format_date('%Y-%m', date_day) as year_month,
    extract(dayofweek from date_day) as day_of_week,
    format_date('%A', date_day) as day_name
from spine
