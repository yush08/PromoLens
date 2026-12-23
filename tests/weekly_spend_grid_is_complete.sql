select household_id, count(*) as weeks
from {{ ref('household_weekly_spend') }}
group by household_id
having count(*) <> 53
