-- The raw table repeats 4,872 rows exactly; distinct removes them.
select distinct campaign_id, coupon_upc, product_id
from {{ source('raw', 'coupons') }}
