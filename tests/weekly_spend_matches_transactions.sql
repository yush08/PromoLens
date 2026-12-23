-- Zero-filling must not add or lose money.
select t.total as transactions_total, w.total as weekly_total
from (select sum(sales_value) as total from {{ ref('stg_transactions') }}) as t
cross join (select sum(sales_value) as total from {{ ref('household_weekly_spend') }}) as w
where abs(t.total - w.total) > 0.01
