/*
  Q9. Sales team view (sales reps who closed the deals)
  Business question : Do some reps' closed sellers activate and sell more? Where are the
                      coaching and lead-routing opportunities?
  Approach          : Won leads in the analysis cohort grouped by SR (anonymised REP-xx).
                      NOTE: SR/SDR ids only exist on WON deals, so MQL->won conversion by
                      rep cannot be measured — we measure what happens AFTER the close.
                      Activation/GMV use full-90-day-window sellers. Reps with < 10 such
                      sellers are flagged. RANK and NTILE(4) put reps into quartiles.
  How to read       : this is a coaching view, not a scorecard — reps receive different
                      lead mixes (see top_channel and online_share).
*/
with rep_deals as (
    select
        r.rep_label,
        f.channel,
        f.lead_type,
        f.days_to_close,
        f.flag_won_before_contact,
        f.has_full_90d_window,
        f.is_activated_90d,
        f.gmv_90d
    from fct_leads f
    join dim_sales_rep r on r.rep_id = f.sr_id
    where f.in_analysis_cohort and f.is_won
),
rep_top_channel as (
    select rep_label, channel,
           row_number() over (partition by rep_label order by count(*) desc, channel) as rn
    from rep_deals
    group by rep_label, channel
),
rep_stats as (
    select
        rep_label,
        count(*)                                                                            as deals_closed,
        percentile_cont(0.5) within group (order by case when not flag_won_before_contact then days_to_close end)
                                                                                            as median_days_to_close,
        round(avg(case when lead_type like 'online%' then 1.0 else 0 end), 4)               as online_share,
        sum(case when has_full_90d_window then 1 else 0 end)                                as sellers_full_90d,
        round(avg(case when has_full_90d_window then case when is_activated_90d then 1.0 else 0 end end), 4)
                                                                                            as activation_rate_90d,
        round(avg(case when has_full_90d_window then gmv_90d end), 2)                       as gmv_90d_per_seller
    from rep_deals
    group by rep_label
)
select
    s.*,
    t.channel                                                                               as top_channel,
    case when s.sellers_full_90d < 10 then true else false end                              as is_low_sample,
    rank()   over (order by s.gmv_90d_per_seller desc nulls last)                           as rank_by_seller_value,
    ntile(4) over (order by s.activation_rate_90d desc nulls last, s.rep_label)                          as activation_quartile
from rep_stats s
join rep_top_channel t on t.rep_label = s.rep_label and t.rn = 1
order by s.deals_closed desc, s.rep_label;
