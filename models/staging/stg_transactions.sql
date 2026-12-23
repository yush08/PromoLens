-- Raw timestamps are UTC. In US Eastern time the package's week numbers are
-- exact Monday-Sunday weeks, so the shopping date must be the Eastern date.
select
    household_id,
    store_id,
    basket_id,
    product_id,
    quantity,
    sales_value,
    retail_disc,
    coupon_disc,
    coupon_match_disc,
    week as week_number,
    cast(
        transaction_timestamp at time zone 'UTC' at time zone 'America/New_York'
        as date
    ) as transaction_date
from {{ source('raw', 'transactions') }}
