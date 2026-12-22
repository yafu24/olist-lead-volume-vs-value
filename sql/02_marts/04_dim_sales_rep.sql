/*
  dim_sales_rep: one row per sales person id.
  The same id can appear as an SDR (qualifies the lead) on some deals and as an
  SR (closes the deal) on others, so the role is a pair of flags, not a column.
  rep_label anonymises ids (REP-01 = most deals overall) — coaching, not blame.
*/
create or replace table dim_sales_rep as
with roles as (
    select sdr_id as rep_id, 1 as as_sdr, 0 as as_sr from stg_closed_deals
    union all
    select sr_id  as rep_id, 0 as as_sdr, 1 as as_sr from stg_closed_deals
),
agg as (
    select rep_id, sum(as_sdr) as deals_as_sdr, sum(as_sr) as deals_as_sr
    from roles
    group by rep_id
)
select
    rep_id,
    'REP-' || lpad(cast(row_number() over (order by deals_as_sdr + deals_as_sr desc, rep_id) as varchar), 2, '0') as rep_label,
    deals_as_sdr,
    deals_as_sr,
    deals_as_sdr > 0 as is_sdr,
    deals_as_sr  > 0 as is_sr
from agg;
