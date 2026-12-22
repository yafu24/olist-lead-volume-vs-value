/*
  Staging: closed deals (one row per won MQL / new seller)
  Rules:
    - won_date kept as timestamp (won_ts) and as DATE (won_date)
    - categorical text lower-cased/trimmed; NULL -> 'unknown' so it shows up in group-bys
    - lead_behaviour_profile can hold two profiles ("cat, wolf"); we keep the full
      value and also take the first one as the primary profile
    - 'True'/'False' text -> boolean; numeric fields via TRY_CAST (bad values -> NULL)
    - declared_monthly_revenue: 0 means "not declared" (flag), very large values flagged
    - flag (not delete) deals whose won date is before the lead's first contact date
*/
create or replace table stg_closed_deals as
with source as (
    select * from raw.closed_deals
),
cleaned as (
    select
        lower(trim(mql_id))                                              as mql_id,
        lower(trim(seller_id))                                           as seller_id,
        lower(trim(sdr_id))                                              as sdr_id,
        lower(trim(sr_id))                                               as sr_id,
        cast(won_date as timestamp)                                      as won_ts,
        cast(cast(won_date as timestamp) as date)                        as won_date,
        coalesce(nullif(lower(trim(business_segment)), ''), 'unknown')   as business_segment,
        coalesce(nullif(lower(trim(lead_type)), ''), 'unknown')          as lead_type,
        coalesce(nullif(replace(lower(trim(lead_behaviour_profile)), ' ', ''), ''), 'unknown')
                                                                         as lead_behaviour_profile,
        coalesce(nullif(split_part(lower(trim(lead_behaviour_profile)), ',', 1), ''), 'unknown')
                                                                         as lead_behaviour_primary,
        case lower(trim(has_company)) when 'true' then true when 'false' then false end as has_company,
        case lower(trim(has_gtin))    when 'true' then true when 'false' then false end as has_gtin,
        coalesce(nullif(lower(trim(average_stock)), ''), 'not_declared') as average_stock,
        coalesce(nullif(lower(trim(business_type)), ''), 'unknown')      as business_type,
        try_cast(declared_product_catalog_size as double)                as declared_product_catalog_size,
        try_cast(declared_monthly_revenue as double)                     as declared_monthly_revenue
    from source
),
deduped as (
    select *, row_number() over (partition by mql_id order by won_ts) as rn
    from cleaned
)
select
    d.mql_id, d.seller_id, d.sdr_id, d.sr_id, d.won_ts, d.won_date,
    d.business_segment, d.lead_type, d.lead_behaviour_profile, d.lead_behaviour_primary,
    d.has_company, d.has_gtin, d.average_stock, d.business_type,
    d.declared_product_catalog_size, d.declared_monthly_revenue,
    case when coalesce(d.declared_monthly_revenue, 0) = 0 then true else false end
                                                                         as flag_revenue_not_declared,
    case when d.declared_monthly_revenue >= p.declared_revenue_outlier then true else false end
                                                                         as flag_revenue_outlier,
    case when d.won_date < m.first_contact_date then true else false end as flag_won_before_contact
from deduped d
cross join params p
left join stg_mql m on m.mql_id = d.mql_id
where d.rn = 1;
