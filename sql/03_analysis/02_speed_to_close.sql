/*
  Q2. Speed to close
  Business question : How long does it take sales to close a lead, by channel and by
                      lead type? Slow channels tie up SDR/SR capacity for longer.
  Approach          : Won leads in the analysis cohort; days_to_close = won_date -
                      first_contact_date. Excludes the 1 flagged deal won "before" first
                      contact. Median and P75 via PERCENTILE_CONT (ordered-set aggregate);
                      UNION ALL stacks two breakdowns into one long table.
  How to read       : median = a typical deal; p75 = the slow quarter of deals.
                      Groups with < 10 deals are flagged as low sample.
*/
with won as (
    select channel, lead_type, days_to_close
    from fct_leads
    where in_analysis_cohort
      and is_won
      and not flag_won_before_contact
),
by_channel as (
    select
        'channel'                                                          as dimension,
        channel                                                            as dimension_value,
        count(*)                                                           as won_deals,
        percentile_cont(0.5)  within group (order by days_to_close)        as median_days,
        percentile_cont(0.75) within group (order by days_to_close)        as p75_days,
        round(avg(days_to_close), 1)                                       as mean_days,
        round(avg(case when days_to_close <= 30 then 1.0 else 0 end), 4)   as share_closed_within_30d
    from won
    group by channel
),
by_lead_type as (
    select
        'lead_type', lead_type, count(*),
        percentile_cont(0.5)  within group (order by days_to_close),
        percentile_cont(0.75) within group (order by days_to_close),
        round(avg(days_to_close), 1),
        round(avg(case when days_to_close <= 30 then 1.0 else 0 end), 4)
    from won
    group by lead_type
),
overall as (
    select
        'overall'                                                          as dimension,
        'All won deals'                                                    as dimension_value,
        count(*)                                                           as won_deals,
        percentile_cont(0.5)  within group (order by days_to_close)        as median_days,
        percentile_cont(0.75) within group (order by days_to_close)        as p75_days,
        round(avg(days_to_close), 1)                                       as mean_days,
        round(avg(case when days_to_close <= 30 then 1.0 else 0 end), 4)   as share_closed_within_30d
    from won
)
select *, case when won_deals < 10 then true else false end as is_low_sample
from (
    select * from overall
    union all select * from by_channel
    union all select * from by_lead_type
) t
order by case dimension when 'overall' then 0 when 'channel' then 1 else 2 end, won_deals desc, dimension_value;
