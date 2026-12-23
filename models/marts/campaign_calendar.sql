with weeks as (
    select distinct week_number, week_start_date, week_start_date + 6 as week_end_date
    from {{ ref('household_weekly_spend') }}
    where is_complete_week
),

bounds as (
    select max(transaction_date) as data_end_date from {{ ref('stg_transactions') }}
),

recipients as (
    select campaign_id, count(*) as recipients
    from {{ ref('stg_campaigns') }}
    group by campaign_id
)

select
    d.campaign_id,
    d.campaign_type,
    d.start_date,
    d.end_date,
    date_diff('day', d.start_date, d.end_date) + 1 as campaign_days,
    r.recipients,
    (select count(*) from weeks as w where w.week_end_date < d.start_date) as history_weeks,
    d.end_date <= b.data_end_date as ends_within_data
from {{ ref('stg_campaign_descriptions') }} as d
cross join bounds as b
left join recipients as r using (campaign_id)
