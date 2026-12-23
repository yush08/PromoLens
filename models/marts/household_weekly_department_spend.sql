-- Sparse: only household-week-departments with a purchase.
select
    t.household_id,
    t.week_number,
    coalesce(p.department, 'UNKNOWN') as department,
    sum(t.sales_value) as sales_value
from {{ ref('stg_transactions') }} as t
left join {{ ref('stg_products') }} as p using (product_id)
group by t.household_id, t.week_number, coalesce(p.department, 'UNKNOWN')
