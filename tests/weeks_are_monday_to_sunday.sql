-- Fails if the UTC to Eastern conversion is wrong: dates would spill across weeks.
select week_number
from {{ ref('stg_transactions') }}
group by week_number
having count(distinct date_trunc('week', transaction_date)) <> 1
