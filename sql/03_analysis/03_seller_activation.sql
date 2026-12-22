/*
  Q3. Seller activation — "closed but never sold"
  Business question : Of the sellers we won, how many actually started selling?
                      A closed deal that never lists or sells anything costs the same to
                      acquire as a good one but produces zero GMV.
  Approach          : Won leads in the analysis cohort.
                      (a) activation_rate_to_date: sold at least once by 2018-08-31, among
                          sellers won by that date.
                      (b) activation_rate_90d: first sale within 90 days of won date, only
                          among sellers whose full 90-day window fits in the data (fair
                          comparison across channels regardless of when they were won).
                      ROLLUP adds an all-channels row.
  How to read       : never_sold_to_date = the "closed but never sold" gap per channel.
*/
select
    coalesce(channel, 'All channels')                                                   as channel,
    grouping(channel)                                                                   as is_total,
    sum(case when is_won_before_data_end then 1 else 0 end)                             as won_sellers,
    sum(case when is_won_before_data_end and is_activated then 1 else 0 end)            as activated_to_date,
    sum(case when is_won_before_data_end and not is_activated then 1 else 0 end)        as never_sold_to_date,
    round(avg(case when is_won_before_data_end then case when is_activated then 1.0 else 0 end end), 4)
                                                                                        as activation_rate_to_date,
    sum(case when has_full_90d_window then 1 else 0 end)                                as won_with_full_90d,
    sum(case when has_full_90d_window and is_activated_90d then 1 else 0 end)           as activated_90d,
    round(avg(case when has_full_90d_window then case when is_activated_90d then 1.0 else 0 end end), 4)
                                                                                        as activation_rate_90d,
    percentile_cont(0.5) within group (order by days_to_first_sale)                     as median_days_to_first_sale
from fct_leads
where in_analysis_cohort
  and is_won
group by rollup (channel)
order by is_total, won_sellers desc, channel;
