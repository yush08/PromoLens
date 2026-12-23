select d.total as department_total, w.total as weekly_total
from (select sum(sales_value) as total from {{ ref('household_weekly_department_spend') }}) as d
cross join (select sum(sales_value) as total from {{ ref('household_weekly_spend') }}) as w
where abs(d.total - w.total) > 0.01
