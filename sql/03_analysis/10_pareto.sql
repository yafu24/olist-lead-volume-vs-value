/*
  Q10. Pareto check — how concentrated is seller GMV?
  Business question : Does a small group of sellers generate most of the funnel's GMV?
  Approach          : All won sellers in the analysis cohort (including those with zero
                      GMV), ranked by GMV to date (2018-08-31). ROW_NUMBER gives each seller
                      a position, a running SUM gives cumulative GMV, NTILE(10) splits them
                      into deciles. Output: one row per decile.
  How to read       : cumulative_share_of_gmv at decile 1 = share of GMV from the top 10%
                      of sellers; at decile 2 = top 20%.
*/
with sellers as (
    select seller_id, channel, gmv_total
    from fct_leads
    where in_analysis_cohort and is_won
),
ranked as (
    select
        *,
        ntile(10) over (order by gmv_total desc, seller_id)                                 as decile,
        sum(gmv_total) over (order by gmv_total desc, seller_id
                             rows between unbounded preceding and current row)              as running_gmv,
        sum(gmv_total) over ()                                                              as total_gmv
    from sellers
)
select
    decile,
    count(*)                                                                                as sellers,
    round(sum(gmv_total), 2)                                                                as gmv,
    round(sum(gmv_total) / max(total_gmv), 4)                                               as share_of_gmv,
    round(max(running_gmv) / max(total_gmv), 4)                                             as cumulative_share_of_gmv,
    round(min(gmv_total), 2)                                                                as min_seller_gmv_in_decile,
    sum(case when gmv_total > 0 then 1 else 0 end)                                          as sellers_with_sales
from ranked
group by decile
order by decile;
