/*
  Staging: orders (one row per order)
  Rules:
    - timestamps cast; a DATE version of the purchase timestamp for daily grain
    - order_status lower-cased
    - is_gmv_eligible = FALSE for 'canceled' and 'unavailable' orders:
      these never turned into revenue, so they are excluded from GMV (kept, flagged)
    - flag orders after data_end_date (thin tail of 20 orders in Sep/Oct-2018)
*/
create or replace table stg_orders as
select
    lower(trim(o.order_id))                                  as order_id,
    lower(trim(o.customer_id))                               as customer_id,
    lower(trim(o.order_status))                              as order_status,
    cast(o.order_purchase_timestamp as timestamp)            as order_purchase_ts,
    cast(cast(o.order_purchase_timestamp as timestamp) as date) as order_purchase_date,
    cast(o.order_approved_at as timestamp)                   as order_approved_ts,
    cast(o.order_delivered_customer_date as timestamp)       as order_delivered_customer_ts,
    cast(cast(o.order_estimated_delivery_date as timestamp) as date) as order_estimated_delivery_date,
    case when lower(trim(o.order_status)) in ('canceled', 'unavailable')
         then false else true end                            as is_gmv_eligible,
    case when cast(cast(o.order_purchase_timestamp as timestamp) as date) > p.data_end_date
         then true else false end                            as flag_after_data_end
from raw.orders o
cross join params p;
