/*
  Staging: sellers (location of every seller that appears in the orders data)
  Note: funnel sellers who never sold are NOT in this file — that absence is
  itself a signal we use (activation).
*/
create or replace table stg_sellers as
select
    lower(trim(seller_id))                 as seller_id,
    trim(seller_zip_code_prefix)           as seller_zip_code_prefix,
    lower(trim(seller_city))               as seller_city,
    upper(trim(seller_state))              as seller_state
from raw.sellers;
