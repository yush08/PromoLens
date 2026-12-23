-- One row per household per campaign, recipients and non-recipients alike.
with households as (
    select distinct household_id from {{ ref('household_weekly_spend') }}
),

grid as (
    select c.campaign_id, c.start_date, h.household_id
    from {{ ref('campaign_calendar') }} as c
    cross join households as h
),

overlapping as (
    select o.campaign_id, r.household_id, count(*) as n
    from {{ ref('campaign_overlap') }} as o
    inner join {{ ref('stg_campaigns') }} as r on r.campaign_id = o.other_campaign_id
    group by o.campaign_id, r.household_id
),

-- Other campaigns live at any point in the 56 days before this one started.
-- They can distort the baseline even when they end before the start date.
recent as (
    select c.campaign_id, r.household_id, count(*) as n
    from {{ ref('campaign_calendar') }} as c
    inner join {{ ref('campaign_calendar') }} as p
        on p.start_date < c.start_date
        and p.end_date >= c.start_date - 56
    inner join {{ ref('stg_campaigns') }} as r on r.campaign_id = p.campaign_id
    group by c.campaign_id, r.household_id
),

pre_spend as (
    select c.campaign_id, t.household_id, sum(t.sales_value) / 8 as pre_weekly_spend
    from {{ ref('campaign_calendar') }} as c
    inner join {{ ref('stg_transactions') }} as t
        on t.transaction_date >= c.start_date - 56
        and t.transaction_date < c.start_date
    group by c.campaign_id, t.household_id
),

flags as (
    select
        g.campaign_id,
        g.household_id,
        r.household_id is not null as is_recipient,
        coalesce(o.n, 0) as overlapping_campaigns,
        coalesce(p.n, 0) as recent_campaigns,
        coalesce(s.pre_weekly_spend, 0) as pre_weekly_spend
    from grid as g
    left join {{ ref('stg_campaigns') }} as r using (campaign_id, household_id)
    left join overlapping as o using (campaign_id, household_id)
    left join recent as p using (campaign_id, household_id)
    left join pre_spend as s using (campaign_id, household_id)
)

select
    *,
    case
        when is_recipient and overlapping_campaigns = 0 then 'clean_recipient'
        when is_recipient then 'overlapped_recipient'
        when overlapping_campaigns = 0 then 'clean_control'
        else 'excluded_control'
    end as analysis_group
from flags
