-- Weekly spend on each campaign's coupon products, for every household and every
-- week of the year. Sparse: only household-weeks with a purchase.
with campaign_products as (
    select distinct campaign_id, product_id from {{ ref('stg_coupons') }}
)

select
    p.campaign_id,
    t.household_id,
    t.week_number,
    sum(t.sales_value) as sales_value
from {{ ref('stg_transactions') }} as t
inner join campaign_products as p using (product_id)
group by p.campaign_id, t.household_id, t.week_number
