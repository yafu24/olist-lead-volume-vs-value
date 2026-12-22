/*
  Staging: order items (one row per order line; key = order_id + order_item_id)
  Rules:
    - price and freight cast to DECIMAL(12,2) (Brazilian reais, BRL)
    - GMV in this project = item price (excludes freight, which goes to logistics)
*/
create or replace table stg_order_items as
select
    lower(trim(order_id))                          as order_id,
    cast(order_item_id as integer)                 as order_item_id,
    lower(trim(product_id))                        as product_id,
    lower(trim(seller_id))                         as seller_id,
    cast(shipping_limit_date as timestamp)         as shipping_limit_ts,
    cast(price as decimal(12, 2))                  as price,
    cast(freight_value as decimal(12, 2))          as freight_value
from raw.order_items;
