/*
  Q4. Revenue per won seller & revenue per MQL
  Business question : What is a lead from each channel actually worth in seller GMV?
  Approach          : Analysis cohort. Sellers won late have less time to sell, so GMV is
                      normalised to fixed windows (first 90 / 180 days after won_date) and
                      only sellers with the FULL window before 2018-08-31 are averaged
                      (90d: won <= 2018-06-03; 180d: won <= 2018-03-05).
                        gmv_90d_per_won_seller = avg 90-day GMV of full-window sellers
                                                 (non-sellers count as 0 — that is the point)
                        revenue_per_mql_90d    = conversion_rate x gmv_90d_per_won_seller
                      i.e. "expected 90-day GMV generated per MQL".
                      Seller GMV is extremely concentrated (top 10% of sellers = ~80% of
                      GMV), so a ROBUST version caps each seller's 90-day GMV at the 99th
                      percentile (winsorising) before averaging: revenue_per_mql_90d_capped.
                      That is the headline metric — one lucky seller should not move budget.
                      A raw cross-check (all GMV to date / MQLs) is included.
  How to read       : revenue_per_mql_90d_capped = BRL of 90-day GMV per lead, robust.
                      Rows with is_low_sample = true (<10 full-window sellers) are noisy.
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
        count(*)                                                                        as mqls,
        sum(case when f.is_won then 1 else 0 end)                                       as won,
        sum(case when f.has_full_90d_window then 1 else 0 end)                          as sellers_full_90d,
        sum(case when f.has_full_90d_window then f.gmv_90d else 0 end)                  as gmv_90d_full_window,
        sum(case when f.has_full_90d_window then least(f.gmv_90d, c.gmv_90d_cap) else 0 end)
                                                                                        as gmv_90d_capped,
        max(case when f.has_full_90d_window then f.gmv_90d end)                         as top_seller_gmv_90d,
        sum(case when f.has_full_180d_window then 1 else 0 end)                         as sellers_full_180d,
        sum(case when f.has_full_180d_window then f.gmv_180d else 0 end)                as gmv_180d_full_window,
        sum(f.gmv_total)                                                                as gmv_to_date
    from fct_leads f
    cross join cap c
    where f.in_analysis_cohort
    group by f.channel
)
select
    s.channel,
    s.mqls,
    s.won,
    round(s.won * 1.0 / s.mqls, 4)                                                      as conversion_rate,
    s.sellers_full_90d,
    round(s.gmv_90d_full_window, 2)                                                     as gmv_90d_full_window,
    round(s.gmv_90d_full_window / nullif(s.sellers_full_90d, 0), 2)                     as gmv_90d_per_won_seller,
    round(s.won * 1.0 / s.mqls * s.gmv_90d_full_window / nullif(s.sellers_full_90d, 0), 2)
                                                                                        as revenue_per_mql_90d,
    round(s.top_seller_gmv_90d / nullif(s.gmv_90d_full_window, 0), 4)                   as top_seller_share_of_gmv_90d,
    round(c.gmv_90d_cap, 2)                                                             as gmv_90d_cap_p99,
    round(s.gmv_90d_capped / nullif(s.sellers_full_90d, 0), 2)                          as gmv_90d_per_won_seller_capped,
    round(s.won * 1.0 / s.mqls * s.gmv_90d_capped / nullif(s.sellers_full_90d, 0), 2)  as revenue_per_mql_90d_capped,
    s.sellers_full_180d,
    round(s.gmv_180d_full_window / nullif(s.sellers_full_180d, 0), 2)                   as gmv_180d_per_won_seller,
    round(s.won * 1.0 / s.mqls * s.gmv_180d_full_window / nullif(s.sellers_full_180d, 0), 2)
                                                                                        as revenue_per_mql_180d,
    round(s.gmv_to_date, 2)                                                             as gmv_to_date,
    round(s.gmv_to_date / s.mqls, 2)                                                    as gmv_to_date_per_mql_raw,
    case when s.sellers_full_90d < 10 then true else false end                          as is_low_sample
from channel_stats s
cross join cap c
order by revenue_per_mql_90d_capped desc nulls last;
