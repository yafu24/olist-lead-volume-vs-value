/*
  Q8. Segment & lead profile — who becomes a high-value seller?
  Business question : Which business segments, lead types, behaviour profiles and business
                      types produce sellers who actually sell?
  Approach          : Won sellers in the analysis cohort with a full 90-day window (fair GMV
                      comparison). One long table via UNION ALL over four profile
                      dimensions. Groups with < 10 sellers flagged low sample.
  How to read       : gmv_90d_per_seller includes sellers who never sold (as 0), so it
                      combines activation and productivity into one number.
*/
with sellers as (
    select business_segment, lead_type, lead_behaviour_primary, business_type,
           is_activated_90d, gmv_90d
    from fct_leads
    where in_analysis_cohort and has_full_90d_window
),
stacked as (
    select 'business_segment' as dimension, business_segment as dimension_value, is_activated_90d, gmv_90d from sellers
    union all
    select 'lead_type', lead_type, is_activated_90d, gmv_90d from sellers
    union all
    select 'lead_behaviour_profile', lead_behaviour_primary, is_activated_90d, gmv_90d from sellers
    union all
    select 'business_type', business_type, is_activated_90d, gmv_90d from sellers
)
select
    dimension,
    dimension_value,
    count(*)                                                                    as sellers_full_90d,
    round(avg(case when is_activated_90d then 1.0 else 0 end), 4)               as activation_rate_90d,
    round(avg(gmv_90d), 2)                                                      as gmv_90d_per_seller,
    round(sum(gmv_90d), 2)                                                      as gmv_90d_total,
    round(sum(gmv_90d) / sum(sum(gmv_90d)) over (partition by dimension), 4)    as share_of_dimension_gmv,
    rank() over (partition by dimension order by avg(gmv_90d) desc)             as rank_within_dimension,
    case when count(*) < 10 then true else false end                            as is_low_sample
from stacked
group by dimension, dimension_value
order by dimension, gmv_90d_per_seller desc, dimension_value;
