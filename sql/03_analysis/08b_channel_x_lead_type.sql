/*
  Q8b. Channel x lead type
  Business question : Is a channel's value driven by the TYPE of business it attracts?
  Approach          : Won sellers (analysis cohort, full 90-day window) cross-tabbed by
                      channel and lead_type. The share of each channel's sellers is computed
                      on ALL cells first, then cells with < 10 sellers are dropped (too small
                      to read).
  How to read       : compare gmv_90d_per_seller within a lead type across channels.
*/
with cells as (
    select
        channel,
        lead_type,
        count(*)                                                                as sellers_full_90d,
        round(avg(case when is_activated_90d then 1.0 else 0 end), 4)           as activation_rate_90d,
        round(avg(gmv_90d), 2)                                                  as gmv_90d_per_seller,
        round(count(*) * 1.0 / sum(count(*)) over (partition by channel), 4)    as share_of_channel_sellers
    from fct_leads
    where in_analysis_cohort and has_full_90d_window
    group by channel, lead_type
)
select *
from cells
where sellers_full_90d >= 10
order by channel, sellers_full_90d desc, lead_type;
