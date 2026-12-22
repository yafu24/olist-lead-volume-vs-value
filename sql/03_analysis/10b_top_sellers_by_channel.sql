/*
  Q10b. Where do the top sellers come from?
  Business question : Which channels produced the top 20% of sellers by GMV?
  Approach          : Same ranking as Q10. NTILE(5) = 1 marks
                      the top 20%. Each channel's share of top sellers is compared with its
                      share of all won sellers (over-index > 1 = punches above its weight).
  How to read       : top20_over_index > 1 means the channel is over-represented among
                      the best sellers.
*/
with sellers as (
    select
        seller_id,
        channel,
        gmv_total,
        ntile(5) over (order by gmv_total desc, seller_id) as quintile
    from fct_leads
    where in_analysis_cohort and is_won
)
select
    channel,
    count(*)                                                                                as won_sellers,
    sum(case when quintile = 1 then 1 else 0 end)                                           as top20_sellers,
    round(sum(case when quintile = 1 then gmv_total else 0 end), 2)                         as top20_gmv,
    round(count(*) * 1.0 / sum(count(*)) over (), 4)                                        as share_of_won_sellers,
    round(sum(case when quintile = 1 then 1 else 0 end) * 1.0
          / sum(sum(case when quintile = 1 then 1 else 0 end)) over (), 4)                  as share_of_top20_sellers,
    round((sum(case when quintile = 1 then 1 else 0 end) * 1.0
           / sum(sum(case when quintile = 1 then 1 else 0 end)) over ())
          / (count(*) * 1.0 / sum(count(*)) over ()), 2)                                    as top20_over_index
from sellers
group by channel
order by top20_sellers desc, channel;
