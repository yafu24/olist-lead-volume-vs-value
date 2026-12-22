/*
  Q1. Funnel by channel
  Business question : How many MQLs does each channel bring, how many become closed
                      deals, and how sure can we be about each channel's conversion rate?
  Approach          : Analysis cohort (MQLs first contacted Jan-May 2018). Conversion =
                      won / MQLs. 95% Wilson score interval computed in SQL (better than
                      the normal approximation for small samples / low rates). ROLLUP adds
                      an "All channels" total row. Full-period conversion (all MQLs Jun-2017
                      to May-2018) is shown with conditional aggregation as a robustness check.
  How to read       : conversion_rate with ci_low/ci_high. Wide intervals or
                      is_low_sample = true mean "don't make budget calls on this alone".
*/
with base as (
    select
        coalesce(channel, 'All channels')                                  as channel,
        grouping(channel)                                                  as is_total,
        sum(case when in_analysis_cohort then 1 else 0 end)                as mqls,
        sum(case when in_analysis_cohort and is_won then 1 else 0 end)     as won,
        count(*)                                                           as mqls_full_period,
        sum(case when is_won then 1 else 0 end)                            as won_full_period
    from fct_leads
    group by rollup (channel)
),
rates as (
    select
        *,
        won * 1.0 / mqls  as p,
        1.96              as z
    from base
)
select
    r.channel,
    r.is_total,
    r.mqls,
    r.won,
    round(r.p, 4)                                                          as conversion_rate,
    -- Wilson score interval
    round((r.p + r.z * r.z / (2 * r.mqls)
           - r.z * sqrt(r.p * (1 - r.p) / r.mqls + r.z * r.z / (4.0 * r.mqls * r.mqls)))
          / (1 + r.z * r.z / r.mqls), 4)                                   as ci_low,
    round((r.p + r.z * r.z / (2 * r.mqls)
           + r.z * sqrt(r.p * (1 - r.p) / r.mqls + r.z * r.z / (4.0 * r.mqls * r.mqls)))
          / (1 + r.z * r.z / r.mqls), 4)                                   as ci_high,
    round(r.mqls * 1.0 / max(case when r.is_total = 1 then r.mqls end) over (), 4) as share_of_mqls,
    case when r.mqls < prm.min_mqls_channel then true else false end       as is_low_sample,
    r.mqls_full_period,
    r.won_full_period,
    round(r.won_full_period * 1.0 / r.mqls_full_period, 4)                 as conversion_rate_full_period
from rates r
cross join params prm
order by r.is_total, r.mqls desc, r.channel;
