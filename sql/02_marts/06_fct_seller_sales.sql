/*
  fct_seller_sales: order-item grain sales for sellers who came from the funnel.
  Grain: one row per (order_id, order_item_id).
  - All order statuses are kept; is_gmv_eligible marks rows that count as GMV
    (canceled / unavailable orders are excluded from GMV).
  - days_since_won and the 90/180-day window flags let us compare sellers fairly
    no matter when they were won.
*/
create or replace table fct_seller_sales as
select
    oi.order_id || '-' || cast(oi.order_item_id as varchar)   as sale_key,
    oi.order_id,
    oi.order_item_id,
    oi.seller_id,
    d.mql_id,
    m.channel,
    d.won_date,
    o.order_purchase_date,
    o.order_status,
    o.is_gmv_eligible,
    oi.price,
    oi.freight_value,
    date_diff('day', d.won_date, o.order_purchase_date)       as days_since_won,
    case when o.order_purchase_date <  d.won_date + p.gmv_window_short then true else false end as is_within_90d,
    case when o.order_purchase_date <  d.won_date + p.gmv_window_long  then true else false end as is_within_180d
from stg_order_items oi
join stg_orders o        on o.order_id  = oi.order_id
join stg_closed_deals d  on d.seller_id = oi.seller_id     -- inner join keeps funnel sellers only
join stg_mql m           on m.mql_id    = d.mql_id
cross join params p
where o.order_purchase_date <= p.data_end_date;
