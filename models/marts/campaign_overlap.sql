-- One row per ordered pair of campaigns whose dates overlap by at least a day.
with pairs as (
    select
        a.campaign_id,
        b.campaign_id as other_campaign_id,
        greatest(a.start_date, b.start_date) as overlap_start_date,
        least(a.end_date, b.end_date) as overlap_end_date
    from {{ ref('campaign_calendar') }} as a
    inner join {{ ref('campaign_calendar') }} as b
        on a.campaign_id <> b.campaign_id
        and a.start_date <= b.end_date
        and b.start_date <= a.end_date
),

shared as (
    select
        a.campaign_id,
        b.campaign_id as other_campaign_id,
        count(*) as shared_recipients
    from {{ ref('stg_campaigns') }} as a
    inner join {{ ref('stg_campaigns') }} as b using (household_id)
    where a.campaign_id <> b.campaign_id
    group by a.campaign_id, b.campaign_id
)

select
    p.*,
    date_diff('day', p.overlap_start_date, p.overlap_end_date) + 1 as overlap_days,
    coalesce(s.shared_recipients, 0) as shared_recipients
from pairs as p
left join shared as s using (campaign_id, other_campaign_id)
