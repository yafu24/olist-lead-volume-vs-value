/*
  dim_channel: one row per acquisition channel (the MQL "origin").
  channel_group buckets channels the way a marketing team budgets them.
  sort_order = rank by MQL volume, used to order visuals consistently.
*/
create or replace table dim_channel as
with volume as (
    select channel, count(*) as mqls
    from stg_mql
    group by channel
)
select
    channel,
    upper(substr(replace(channel, '_', ' '), 1, 1)) || substr(replace(channel, '_', ' '), 2) as channel_label,
    case
        when channel in ('paid_search', 'display', 'other_publicities') then 'Paid media'
        when channel in ('organic_search', 'direct_traffic', 'referral', 'email') then 'Owned & earned'
        when channel = 'social' then 'Social'
        else 'Unattributed'
    end as channel_group,
    row_number() over (order by mqls desc, channel) as sort_order
from volume;
