-- Which campaigns can support a fair lift estimate? Thresholds: dbt_project.yml
with groups as (
    select
        campaign_id,
        count(*) filter (where analysis_group = 'clean_recipient') as clean_recipients,
        count(*) filter (where analysis_group = 'clean_recipient' and recent_campaigns = 0)
            as clean_recipients_no_recent,
        count(*) filter (where analysis_group = 'clean_control' and pre_weekly_spend > 0)
            as clean_active_controls,
        avg(pre_weekly_spend) filter (where analysis_group = 'clean_recipient')
            as clean_recipient_pre_spend,
        avg(pre_weekly_spend) filter (where analysis_group = 'clean_control' and pre_weekly_spend > 0)
            as clean_control_pre_spend
    from {{ ref('household_campaign_exposure') }}
    group by campaign_id
),

checks as (
    select
        c.*,
        g.* exclude (campaign_id),
        1 - g.clean_recipients / c.recipients as overlap_share,
        c.history_weeks >= {{ var('min_history_weeks') }} as has_history,
        c.recipients >= {{ var('min_recipients') }} as has_recipients,
        g.clean_active_controls >= {{ var('min_clean_controls') }} as has_controls,
        1 - g.clean_recipients / c.recipients <= {{ var('max_overlap_share') }} as has_low_overlap
    from {{ ref('campaign_calendar') }} as c
    inner join groups as g using (campaign_id)
)

select
    *,
    has_history and has_recipients and has_controls and has_low_overlap and ends_within_data
        as passes_screen
from checks
