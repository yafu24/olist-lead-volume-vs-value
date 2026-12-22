/*
  Q5. Lead volume vs lead value (headline view)
  Business question : Do the channels that bring the most leads also bring the most value?
  Approach          : Same definitions as Q4 (robust, P99-capped 90-day GMV). RANK() channels
                      by MQL volume and, separately, by revenue per MQL; rank_gap shows how far
                      apart the two views are. Share of MQLs vs share of expected 90-day GMV
                      shows who over- or under-delivers relative to the leads they consume.
  How to read       : value_index = 1.00 means the channel's leads are worth exactly the
                      average lead; 2.00 = twice the average; 0.25 = a quarter.
                      rank_gap < 0 = the channel looks better on volume than on value.
*/
with cap as (
    -- 99th percentile of 90-day GMV among full-window won sellers (the winsorising cap)
    select percentile_cont(0.99) within group (order by gmv_90d) as gmv_90d_cap
    from fct_leads
    where in_analysis_cohort and has_full_90d_window
),
channel_stats as (
    select
        f.channel,
        count(*)                                                                as mqls,
        sum(case when f.is_won then 1 else 0 end)                               as won,
        sum(case when f.has_full_90d_window then 1 else 0 end)                  as sellers_full_90d,
        sum(case when f.has_full_90d_window then least(f.gmv_90d, c.gmv_90d_cap) else 0 end) as gmv_90d_capped
    from fct_leads f
    cross join cap c
    where f.in_analysis_cohort
    group by f.channel
),
valued as (
    select
        *,
        won * 1.0 / mqls * gmv_90d_capped / nullif(sellers_full_90d, 0)         as revenue_per_mql_90d,
        -- expected 90-day GMV from the channel's whole MQL volume
        won * gmv_90d_capped / nullif(sellers_full_90d, 0)                      as expected_gmv_90d
    from channel_stats
),
overall as (
    select sum(expected_gmv_90d) / sum(mqls) as avg_revenue_per_mql_90d,
           sum(mqls)             as total_mqls,
           sum(expected_gmv_90d) as total_expected_gmv_90d
    from valued
)
select
    v.channel,
    v.mqls,
    rank() over (order by v.mqls desc)                                          as rank_by_volume,
    round(v.revenue_per_mql_90d, 2)                                             as revenue_per_mql_90d,
    rank() over (order by coalesce(v.revenue_per_mql_90d, 0) desc)              as rank_by_value,
    rank() over (order by coalesce(v.revenue_per_mql_90d, 0) desc)
      - rank() over (order by v.mqls desc)                                      as rank_gap,
    round(v.mqls * 1.0 / o.total_mqls, 4)                                       as share_of_mqls,
    round(v.expected_gmv_90d / o.total_expected_gmv_90d, 4)                     as share_of_expected_gmv_90d,
    round(v.revenue_per_mql_90d / o.avg_revenue_per_mql_90d, 2)                 as value_index,
    round(o.avg_revenue_per_mql_90d, 2)                                         as avg_revenue_per_mql_90d,
    case when v.sellers_full_90d < 10 then true else false end                  as is_low_sample
from valued v
cross join overall o
order by v.mqls desc, v.channel;
