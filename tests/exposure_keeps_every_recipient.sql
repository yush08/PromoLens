select e.n as in_exposure, r.n as in_raw
from (select count(*) as n from {{ ref('household_campaign_exposure') }} where is_recipient) as e
cross join (select count(*) as n from {{ ref('stg_campaigns') }}) as r
where e.n <> r.n
