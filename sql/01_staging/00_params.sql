/*
  Project parameters — every threshold used downstream lives here, in one place,
  so a reviewer can see (and change) the rules without hunting through queries.

  data_end_date   : last day of reliable order data. The orders table has ~6,000
                    orders/month through Aug-2018 and only 20 orders after that,
                    so 2018-08-31 is treated as the end of the observation window.
  cohort_start/end: the "analysis cohort" of MQLs. Closed-deal tracking only
                    starts in Dec-2017, so 2017 MQLs convert at 0-5% vs ~13% in
                    2018 — a data-collection artifact, not a channel effect.
                    Headline metrics use MQLs first contacted Jan-May 2018.
  gmv_window_*    : days after won_date used to normalise seller GMV, so sellers
                    won late are not penalised for having less time to sell.
  min_mqls_*      : minimum sample sizes before we trust a rate.
  GMV cap (P99)   : seller GMV is very concentrated (one seller = 74k BRL in 90
                    days). For the robust value metric each seller's 90-day GMV is
                    capped (winsorised) at the 99th percentile of won sellers. It is
                    written as a literal 0.99 in Q4/Q5 because PERCENTILE_CONT needs
                    a constant argument.
*/
create or replace table params as
select
    date '2018-08-31' as data_end_date,
    date '2018-01-01' as cohort_start,
    date '2018-05-31' as cohort_end,
    90                as gmv_window_short,
    180               as gmv_window_long,
    100               as min_mqls_channel,
    30                as min_mqls_landing_page,
    1000000.0         as declared_revenue_outlier;
