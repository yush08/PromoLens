-- A household's cost in one campaign cannot exceed its coupons for the whole year,
-- and the campaign-product part cannot exceed the full amount.
select c.campaign_id, c.household_id
from {{ ref('coupon_cost') }} as c
inner join (
    select household_id, sum(coupon_disc + coupon_match_disc) as year_total
    from {{ ref('household_weekly_spend') }}
    group by household_id
) as y using (household_id)
where c.coupon_cost > y.year_total + 0.01
    or c.campaign_product_coupon_cost > c.coupon_cost + 0.01
