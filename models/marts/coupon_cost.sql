-- Coupon discounts on each recipient's purchases during each campaign.
-- Do not sum across campaigns: when two overlap, a purchase counts in both.
with campaign_products as (
    select distinct campaign_id, product_id from {{ ref('stg_coupons') }}
),

coupon_lines as (
    select * from {{ ref('stg_transactions') }}
    where coupon_disc > 0 or coupon_match_disc > 0
),

redemptions as (
    select campaign_id, household_id, count(*) as redemptions
    from {{ ref('stg_coupon_redemptions') }}
    group by campaign_id, household_id
),

costs as (
    select
        r.campaign_id,
        r.household_id,
        coalesce(sum(t.coupon_disc), 0) as coupon_disc,
        coalesce(sum(t.coupon_match_disc), 0) as coupon_match_disc,
        coalesce(sum(t.coupon_disc) filter (where p.product_id is not null), 0)
            as campaign_product_coupon_disc,
        coalesce(sum(t.coupon_match_disc) filter (where p.product_id is not null), 0)
            as campaign_product_coupon_match_disc
    from {{ ref('stg_campaigns') }} as r
    inner join {{ ref('campaign_calendar') }} as c using (campaign_id)
    left join coupon_lines as t
        on t.household_id = r.household_id
        and t.transaction_date between c.start_date and c.end_date
    left join campaign_products as p
        on p.campaign_id = r.campaign_id
        and p.product_id = t.product_id
    group by r.campaign_id, r.household_id
)

select
    c.*,
    c.coupon_disc + c.coupon_match_disc as coupon_cost,
    c.campaign_product_coupon_disc + c.campaign_product_coupon_match_disc
        as campaign_product_coupon_cost,
    coalesce(r.redemptions, 0) as redemptions
from costs as c
left join redemptions as r using (campaign_id, household_id)
