-- Energy-poverty / affordability indicator dimension.

select *
from unnest([
    struct(
        'ilc_mdes01' as indicator_code,
        'inability_keep_home_warm' as indicator_name,
        'Share of population unable to keep home adequately warm' as description
    ),
    struct(
        'ilc_mdes07' as indicator_code,
        'utility_bill_arrears' as indicator_name,
        'Share of population with arrears on utility bills' as description
    )
]) as i
