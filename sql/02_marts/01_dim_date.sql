/*
  dim_date: continuous calendar (one row per day) covering the whole project window.
  A continuous date table is required for time intelligence in Power BI/DAX.
*/
create or replace table dim_date as
with days as (
    select cast(d as date) as date_day
    from generate_series(date '2017-06-01', date '2018-12-31', interval 1 day) as t(d)
)
select
    date_day,
    extract(year from date_day)                         as year,
    extract(quarter from date_day)                      as quarter,
    'Q' || cast(extract(quarter from date_day) as varchar) as quarter_label,
    extract(month from date_day)                        as month_number,
    strftime(date_day, '%B')                            as month_name,
    strftime(date_day, '%b %Y')                         as month_label,
    strftime(date_day, '%Y-%m')                         as year_month,
    extract(year from date_day) * 100 + extract(month from date_day) as year_month_sort,
    cast(date_trunc('month', date_day) as date)         as month_start,
    cast(date_trunc('week', date_day) as date)          as week_start,
    extract(isodow from date_day)                       as day_of_week,
    case when extract(isodow from date_day) in (6, 7) then true else false end as is_weekend
from days;
