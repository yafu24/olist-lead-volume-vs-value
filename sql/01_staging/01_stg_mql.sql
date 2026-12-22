/*
  Staging: marketing qualified leads (one row per MQL)
  Rules:
    - ids and text are lower-cased and trimmed
    - first_contact_date cast to DATE
    - origin -> channel; NULL/blank origin mapped to 'unknown' (flagged, not deleted)
    - defensive de-duplication on mql_id (raw file has 0 duplicates)
*/
create or replace table stg_mql as
with source as (
    select * from raw.marketing_qualified_leads
),
cleaned as (
    select
        lower(trim(mql_id))                                   as mql_id,
        cast(first_contact_date as date)                      as first_contact_date,
        lower(trim(landing_page_id))                          as landing_page_id,
        coalesce(nullif(lower(trim(origin)), ''), 'unknown')  as channel,
        case when origin is null or trim(origin) = ''
             then true else false end                         as flag_origin_missing
    from source
),
deduped as (
    select
        *,
        row_number() over (partition by mql_id order by first_contact_date) as rn
    from cleaned
)
select mql_id, first_contact_date, landing_page_id, channel, flag_origin_missing
from deduped
where rn = 1;
