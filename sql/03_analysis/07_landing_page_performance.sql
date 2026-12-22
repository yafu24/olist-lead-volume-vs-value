/*
  Q7. Landing page performance
  Business question : Which landing pages convert leads best, and which underperform?
  Approach          : Analysis cohort. Only pages with >= 30 MQLs (params.min_mqls_landing_page)
                      — below that a single deal swings the rate by 3+ points. Wilson 95% CI,
                      index vs the cohort average, the page's main channel (ROW_NUMBER to pick
                      the top channel per page), and RANK by conversion.
  How to read       : conversion_index > 1 = converts better than the average lead.
                      If a page's CI does not overlap the average, the difference is solid.
*/
with page_channel as (
    select
        landing_page_id,
        channel,
        count(*)                                                                as mqls,
        row_number() over (partition by landing_page_id order by count(*) desc, channel) as rn
    from fct_leads
    where in_analysis_cohort
    group by landing_page_id, channel
),
page_stats as (
    select
        landing_page_id,
        count(*)                                                                as mqls,
        sum(case when is_won then 1 else 0 end)                                 as won,
        sum(case when has_full_90d_window then 1 else 0 end)                    as sellers_full_90d,
        sum(case when has_full_90d_window then gmv_90d else 0 end)              as gmv_90d_full_window
    from fct_leads
    where in_analysis_cohort
    group by landing_page_id
),
cohort_avg as (
    select avg(case when is_won then 1.0 else 0 end) as avg_conversion
    from fct_leads
    where in_analysis_cohort
),
eligible as (
    select s.*, s.won * 1.0 / s.mqls as p
    from page_stats s
    cross join params prm
    where s.mqls >= prm.min_mqls_landing_page
)
select
    lp.landing_page_label,
    e.mqls,
    e.won,
    round(e.p, 4)                                                               as conversion_rate,
    round((e.p + 1.96 * 1.96 / (2 * e.mqls) - 1.96 * sqrt(e.p * (1 - e.p) / e.mqls + 1.96 * 1.96 / (4.0 * e.mqls * e.mqls)))
          / (1 + 1.96 * 1.96 / e.mqls), 4)                                      as ci_low,
    round((e.p + 1.96 * 1.96 / (2 * e.mqls) + 1.96 * sqrt(e.p * (1 - e.p) / e.mqls + 1.96 * 1.96 / (4.0 * e.mqls * e.mqls)))
          / (1 + 1.96 * 1.96 / e.mqls), 4)                                      as ci_high,
    round(e.p / a.avg_conversion, 2)                                            as conversion_index,
    rank() over (order by e.p desc)                                             as conversion_rank,
    pc.channel                                                                  as main_channel,
    round(pc.mqls * 1.0 / e.mqls, 4)                                            as main_channel_share,
    round(e.won * 1.0 / e.mqls * e.gmv_90d_full_window / nullif(e.sellers_full_90d, 0), 2) as revenue_per_mql_90d
from eligible e
cross join cohort_avg a
join dim_landing_page lp on lp.landing_page_id = e.landing_page_id
join page_channel pc     on pc.landing_page_id = e.landing_page_id and pc.rn = 1
order by conversion_rate desc, lp.landing_page_label;
