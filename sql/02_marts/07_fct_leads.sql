/*
  fct_leads: one row per MQL — the central fact table of the funnel.
  MQL -> (won?) -> seller -> (sold?) -> GMV, all on one row so every funnel
  metric is a simple aggregate.
  - is_won / days_to_close come from the closed-deals table (left join: most MQLs never close)
  - seller outcomes are rolled up from fct_seller_sales (GMV-eligible rows only)
  - has_full_90d_window / has_full_180d_window: TRUE when the seller was won early
    enough that the whole window fits before data_end_date. Only those sellers are
    used for window-normalised GMV and activation, otherwise late wins look worse.
*/
create or replace table fct_leads as
with seller_rollup as (
    select
        seller_id,
        min(case when is_gmv_eligible then order_purchase_date end)                           as first_sale_date,
        count(distinct case when is_gmv_eligible then order_id end)                           as orders_total,
        sum(case when is_gmv_eligible then price else 0 end)                                  as gmv_total,
        sum(case when is_gmv_eligible and is_within_90d  then price else 0 end)               as gmv_90d,
        sum(case when is_gmv_eligible and is_within_180d then price else 0 end)               as gmv_180d
    from fct_seller_sales
    group by seller_id
)
select
    m.mql_id,
    m.first_contact_date,
    cast(date_trunc('month', m.first_contact_date) as date)          as contact_month,
    m.channel,
    m.landing_page_id,
    m.flag_origin_missing,
    case when m.first_contact_date between p.cohort_start and p.cohort_end
         then true else false end                                     as in_analysis_cohort,
    -- funnel stage 2: closed deal
    case when d.mql_id is not null then true else false end           as is_won,
    d.won_date,
    date_diff('day', m.first_contact_date, d.won_date)                as days_to_close,
    d.seller_id,
    d.sdr_id,
    d.sr_id,
    d.business_segment,
    d.lead_type,
    d.lead_behaviour_primary,
    d.business_type,
    coalesce(d.flag_won_before_contact, false)                        as flag_won_before_contact,
    -- observation windows (NULL for leads that never closed)
    case when d.mql_id is null then null
         when d.won_date <= p.data_end_date then true else false end  as is_won_before_data_end,
    case when d.mql_id is null then null
         when d.won_date + p.gmv_window_short - 1 <= p.data_end_date then true else false end as has_full_90d_window,
    case when d.mql_id is null then null
         when d.won_date + p.gmv_window_long - 1 <= p.data_end_date then true else false end  as has_full_180d_window,
    -- funnel stage 3: activation (first sale)
    s.first_sale_date,
    date_diff('day', d.won_date, s.first_sale_date)                   as days_to_first_sale,
    case when s.first_sale_date is not null then true else false end  as is_activated,
    case when s.first_sale_date < d.won_date + p.gmv_window_short
         then true else false end                                     as is_activated_90d,
    -- funnel stage 4: value (0 for leads with no sales, so SUM/COUNT = revenue per lead)
    coalesce(s.orders_total, 0)                                       as orders_total,
    coalesce(s.gmv_total, 0)                                          as gmv_total,
    coalesce(s.gmv_90d, 0)                                            as gmv_90d,
    coalesce(s.gmv_180d, 0)                                           as gmv_180d
from stg_mql m
cross join params p
left join stg_closed_deals d on d.mql_id   = m.mql_id
left join seller_rollup s    on s.seller_id = d.seller_id;
