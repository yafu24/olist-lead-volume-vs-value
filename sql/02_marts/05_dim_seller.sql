/*
  dim_seller: one row per seller that came through the marketing funnel (a won deal).
  Combines the deal profile with location (location only exists for sellers
  that appear in the orders data, i.e. sellers who have sold at least once).
*/
create or replace table dim_seller as
select
    d.seller_id,
    d.mql_id,
    m.channel,
    d.won_date,
    d.business_segment,
    d.lead_type,
    d.lead_behaviour_profile,
    d.lead_behaviour_primary,
    d.business_type,
    d.has_company,
    d.has_gtin,
    d.average_stock,
    d.declared_product_catalog_size,
    d.declared_monthly_revenue,
    d.flag_revenue_not_declared,
    d.flag_revenue_outlier,
    coalesce(s.seller_state, 'not_in_orders') as seller_state,
    coalesce(s.seller_city, 'not_in_orders')  as seller_city
from stg_closed_deals d
join stg_mql m      on m.mql_id = d.mql_id
left join stg_sellers s on s.seller_id = d.seller_id;
