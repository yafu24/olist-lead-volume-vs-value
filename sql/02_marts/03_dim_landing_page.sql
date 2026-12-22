/*
  dim_landing_page: one row per landing page, with an anonymised, readable label
  (LP-001 = highest-volume page) and a flag for pages with enough volume to analyse.
*/
create or replace table dim_landing_page as
with pages as (
    select
        landing_page_id,
        count(*)                as mqls_all_time,
        min(first_contact_date) as first_seen,
        max(first_contact_date) as last_seen
    from stg_mql
    group by landing_page_id
)
select
    p.landing_page_id,
    'LP-' || lpad(cast(row_number() over (order by p.mqls_all_time desc, p.landing_page_id) as varchar), 3, '0') as landing_page_label,
    p.mqls_all_time,
    p.first_seen,
    p.last_seen,
    case when p.mqls_all_time >= prm.min_mqls_landing_page then true else false end as is_high_volume
from pages p
cross join params prm;
