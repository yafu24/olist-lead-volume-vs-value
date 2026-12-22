/*
  Q6. Monthly cohorts (by first-contact month)
  Business question : Is lead quality improving or getting worse over time?
  Approach          : Group ALL MQLs (Jun-2017 to May-2018) by first-contact month.
                      Per cohort: MQLs, won, conversion, wins within 30/90 days of first
                      contact (comparable across cohorts), 90-day GMV per MQL (full-window
                      sellers only, as in Q4), running total of MQLs (window SUM) and
                      month-over-month change in MQLs (LAG).
  How to read       : 2017 cohorts look terrible because closed-deal tracking only starts
                      Dec-2017 — that is why headline metrics use the 2018 cohorts
                      (in_analysis_cohort = true). won_within_90d_rate is the fairest
                      trend line because every cohort has had at least 90 days to close.
*/
with cohorts as (
    select
        contact_month,
        bool_or(in_analysis_cohort)                                                     as in_analysis_cohort,
        count(*)                                                                        as mqls,
        sum(case when is_won then 1 else 0 end)                                         as won,
        sum(case when is_won and days_to_close between 0 and 30 then 1 else 0 end)      as won_within_30d,
        sum(case when is_won and days_to_close between 0 and 90 then 1 else 0 end)      as won_within_90d,
        sum(case when has_full_90d_window then 1 else 0 end)                            as sellers_full_90d,
        sum(case when has_full_90d_window then gmv_90d else 0 end)                      as gmv_90d_full_window
    from fct_leads
    group by contact_month
)
select
    strftime(contact_month, '%Y-%m')                                                    as cohort_month,
    in_analysis_cohort,
    mqls,
    sum(mqls) over (order by contact_month rows between unbounded preceding and current row) as running_total_mqls,
    mqls - lag(mqls) over (order by contact_month)                                      as mqls_mom_change,
    won,
    round(won * 1.0 / mqls, 4)                                                          as conversion_rate,
    round(won_within_30d * 1.0 / mqls, 4)                                               as won_within_30d_rate,
    round(won_within_90d * 1.0 / mqls, 4)                                               as won_within_90d_rate,
    sellers_full_90d,
    round(won * 1.0 / mqls * gmv_90d_full_window / nullif(sellers_full_90d, 0), 2)      as revenue_per_mql_90d
from cohorts
order by contact_month;
