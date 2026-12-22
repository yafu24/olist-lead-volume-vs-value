/*
  Q6b. Cohort conversion curve (classic cohort triangle)
  Business question : How quickly does each monthly cohort of leads turn into deals?
  Approach          : For every cohort month x "months since first contact" (0-6), the
                      CUMULATIVE share of the cohort that has closed. A row is only produced
                      when that many months have been observed for the cohort (deals data
                      runs to Nov-2018), otherwise it is NULL — never a misleading zero.
  How to read       : read across a row to see a cohort mature; read down a column to
                      compare cohorts at the same age.
*/
with offsets as (
    select m as months_since_contact from generate_series(0, 6) as t(m)
),
cohort_size as (
    select contact_month, count(*) as mqls
    from fct_leads
    where in_analysis_cohort
    group by contact_month
),
wins as (
    select
        contact_month,
        -- whole months between contact month and won month
        (extract(year from won_date) - extract(year from contact_month)) * 12
          + (extract(month from won_date) - extract(month from contact_month))          as won_month_offset
    from fct_leads
    where in_analysis_cohort and is_won and not flag_won_before_contact
),
grid as (
    select c.contact_month, c.mqls, o.months_since_contact
    from cohort_size c
    cross join offsets o
)
select
    strftime(g.contact_month, '%Y-%m')                                                  as cohort_month,
    g.mqls,
    g.months_since_contact,
    case when g.contact_month + to_months(g.months_since_contact) <= date '2018-11-01'
         then round(count(w.won_month_offset) * 1.0 / g.mqls, 4)
    end                                                                                 as cumulative_conversion
from grid g
left join wins w
       on w.contact_month = g.contact_month
      and w.won_month_offset <= g.months_since_contact
group by g.contact_month, g.mqls, g.months_since_contact
order by g.contact_month, g.months_since_contact;
