-- Composite keys: each of these must be unique at its grain.
select 'stg_transactions' as model, count(*) - count(distinct (basket_id, product_id)) as duplicates
from {{ ref('stg_transactions') }} having duplicates > 0
union all
select 'stg_campaigns', count(*) - count(distinct (campaign_id, household_id)) as d
from {{ ref('stg_campaigns') }} having d > 0
union all
select 'stg_coupons', count(*) - count(distinct (campaign_id, coupon_upc, product_id)) as d
from {{ ref('stg_coupons') }} having d > 0
union all
select 'household_weekly_spend', count(*) - count(distinct (household_id, week_number)) as d
from {{ ref('household_weekly_spend') }} having d > 0
union all
select 'campaign_overlap', count(*) - count(distinct (campaign_id, other_campaign_id)) as d
from {{ ref('campaign_overlap') }} having d > 0
union all
select 'household_campaign_exposure', count(*) - count(distinct (campaign_id, household_id)) as d
from {{ ref('household_campaign_exposure') }} having d > 0
union all
select 'coupon_cost', count(*) - count(distinct (campaign_id, household_id)) as d
from {{ ref('coupon_cost') }} having d > 0
union all
select 'household_weekly_department_spend', count(*) - count(distinct (household_id, week_number, department)) as d
from {{ ref('household_weekly_department_spend') }} having d > 0
union all
select 'campaign_product_weekly_spend', count(*) - count(distinct (campaign_id, household_id, week_number)) as d
from {{ ref('campaign_product_weekly_spend') }} having d > 0
