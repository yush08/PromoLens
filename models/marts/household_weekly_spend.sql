-- Every household in every week, with zeros for weeks without a purchase.
-- Dropping those weeks would hide lift that comes from shopping more often.
with weeks as (
    select
        week_number,
        cast(date_trunc('week', min(transaction_date)) as date) as week_start_date
    from {{ ref('stg_transactions') }}
    group by week_number
),

households as (
    select distinct household_id from {{ ref('stg_transactions') }}
),

spend as (
    select
        household_id,
        week_number,
        sum(sales_value) as sales_value,
        count(distinct basket_id) as trips,
        sum(coupon_disc) as coupon_disc,
        sum(coupon_match_disc) as coupon_match_disc
    from {{ ref('stg_transactions') }}
    group by household_id, week_number
)

select
    h.household_id,
    w.week_number,
    w.week_start_date,
    -- week 1 holds a single day, Sunday Jan 1 2017
    w.week_number > 1 as is_complete_week,
    coalesce(s.sales_value, 0) as sales_value,
    coalesce(s.trips, 0) as trips,
    coalesce(s.coupon_disc, 0) as coupon_disc,
    coalesce(s.coupon_match_disc, 0) as coupon_match_disc
from households as h
cross join weeks as w
left join spend as s using (household_id, week_number)
