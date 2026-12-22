# Methodology and limitations

Every rule, threshold, assumption and caveat in one place. The parameters live in `sql/01_staging/00_params.sql`. The cleaning rules are in [data_dictionary.md](data_dictionary.md).

## 1. Scope and data window
| Item | Value | Why |
|---|---|---|
| Leads | 8,000 MQLs, first contact Jun 2017 – May 2018 | Full marketing-funnel dataset |
| Closed deals | {{won_total_raw}}, won Dec 2017 – Nov 2018 | Full closed-deals dataset |
| Order data end (`data_end_date`) | 31 Aug 2018 | Orders run at a steady monthly volume to Aug 2018, then drop to a handful (see `docs/data_profile.md`). No funnel seller has an order after 29 Aug 2018 |
| **Analysis cohort** | MQLs first contacted **1 Jan – 31 May 2018** ({{cohort_mqls}} MQLs, {{cohort_won}} won) | Closed-deal tracking starts in Dec 2017. 2017 cohorts convert at {{conversion_2017_min}}–{{conversion_2017_max}} versus {{conversion_2018_min}}–{{conversion_2018_max}} for 2018. Including them would penalise channels that happened to be bigger in 2017 |

Full-period numbers (all 8,000 MQLs) are kept in `results/01_funnel_by_channel.csv` as a robustness check. The channel ordering by conversion is the same.

## 2. Metric definitions
| Metric | Definition |
|---|---|
| Conversion rate | Won deals ÷ MQLs |
| GMV | Sum of order-item `price` (BRL), excluding freight and excluding orders with status `canceled` or `unavailable` |
| Activation (to date) | Won seller with ≥1 GMV-eligible order by 31 Aug 2018, among sellers won by that date |
| Activation (90d) | First sale within 90 days of `won_date`, among sellers with a **full 90-day window** (won on or before 3 Jun 2018) |
| 90-day GMV | GMV from orders placed in days 0–89 after `won_date`. Only full-window sellers are averaged; sellers with no sales count as 0 |
| P99 cap (winsorising) | Each seller's 90-day GMV is capped at the 99th percentile of full-window won sellers ({{gmv_cap_p99}}) |
| **Revenue per MQL (90d)** | Conversion rate × average capped 90-day GMV per full-window won seller = expected 90-day seller GMV per lead |
| Value index | Channel revenue per MQL ÷ MQL-weighted average across channels ({{avg_rpm}}) |
| Days to close | `won_date − first_contact_date`; the one deal with a negative value is excluded |

Why "per won seller with a full window" and not simply total GMV ÷ MQLs? A seller won in July 2018 has at most two months of data, so total-to-date GMV punishes channels whose deals closed later. The raw version is still reported (`gmv_to_date_per_mql_raw`) as a cross-check.

## 3. Thresholds
| Threshold | Value | Used in |
|---|---|---|
| Minimum MQLs to trust a channel conversion rate | 100 | Q1 (`is_low_sample`), chi-square test |
| Minimum full-window sellers to trust a value metric | 10 | Q4, Q5, Q8, Q9, scenario model |
| Minimum MQLs for a landing page | 30 | Q7 ({{lp_count_eligible}} pages qualify) |
| Declared-revenue outlier flag | ≥ R$1,000,000/month | `stg_closed_deals` |

Display, other publicities and "other" fall below the value threshold. They're shown but greyed out and never used for decisions.

## 4. Statistics
- **Wilson 95% intervals** for conversion rates, computed in SQL and cross-checked with `statsmodels` (all match: {{wilson_all_match}}). Wilson behaves well for small n and low rates, where the normal approximation can go below 0%.
- **Chi-square test of independence** (channel × won), channels with ≥100 MQLs: χ² = {{chi2}}, dof = {{chi2_dof}}, p {{chi2_p}}. Conversion differs across channels by more than chance.
- **Bootstrap** (2,000 resamples of leads within each channel, fixed seeds) for revenue-per-MQL intervals and paired comparisons. Paid search > social in {{prob_paid_beats_social}} of resamples, > email in {{prob_paid_beats_email}}, > organic search in {{prob_paid_beats_organic}}.

## 5. Budget scenario assumptions (ASSUMED, ILLUSTRATIVE)
- **Cost per lead** per channel: `results/assumptions.csv`. Industry-style guesses in BRL. Organic, direct and referral get low but non-zero costs (content, SEO, staff time, partner incentives).
- **Take rate** (Olist's commission): 10% and 20%, shown at both ends.
- **Quarterly figures** = Jan–May cohort figures × 3/5.
- **Payback** = CAC per won seller ÷ (monthly GMV at the first-90-day pace × take rate). This assumes sellers keep their first-90-day pace, so it's approximate.
- **Only channels you can buy more of per lead** (paid search, social, display, other publicities) are candidates for reallocation. The code picks the lowest and highest GMV-per-R$ channels among those with enough data (here: {{realloc_from}} → {{realloc_to}}).
- **Sensitivity:** each CPL ±50% one at a time (social stays last in every case), and all CPLs varied at once over 5,000 random draws (paid search beats social in {{joint_paid_beats_social}}). Break-even: paid search wins unless its CPL exceeds {{breakeven_cpl_ratio_x}} social's.
- **Diminishing returns** case: incremental leads at 50% of current value.
- **To make it real:** replace `assumed_cpl_brl` with actual spend ÷ MQLs per channel from the ad platforms or Finance, then re-run `python run_all.py` (or edit the yellow cells in Excel).

## 6. Limitations and caveats
1. **No spend data.** CAC, payback and ROI are scenarios, not measurements.
2. **Single-touch attribution.** `origin` gives one channel per lead (probably first or last touch, which isn't documented). Channels that assist, like social for awareness, are undervalued. {{share_mqls_unknown}} of MQLs are "unknown", a tracking gap that's treated as its own group and excluded from reallocation.
3. **Survivorship and censoring.** Order data ends 31 Aug 2018. Late wins have no full window, and 180-day metrics rest on far fewer sellers (early 2018 wins only). Lifetime value isn't observable.
4. **Small samples.** Only {{won_full_90d}} won sellers have a full 90-day window. Several channels and segments have fewer than 10. Intervals are wide and shown everywhere.
5. **Heavy concentration.** The top 10% of sellers make {{top10_gmv_share}} of GMV. Uncapped averages swing with single sellers ("unknown" falls from {{rpm_uncapped_unknown}} to {{rpm_unknown}} per MQL once capped). That's why the headline metric is capped.
6. **Correlation ≠ causation.** Channels differ in the businesses they attract (lead type, segment). A channel's value may come from its mix, not the channel itself. Only a controlled test settles it.
7. **Sales-rep view is post-close only.** Rep ids exist only on won deals, so rep-level conversion can't be measured. Reps also receive different lead mixes.
8. **GMV ≠ profit.** No seller margins, refunds or Olist's actual take rate in the data.
9. **Self-reported fields** (declared revenue, catalog size, has_company) are mostly blank (~92%) and weren't used.
10. **The dataset is anonymised and possibly sampled** by Olist. The absolute numbers describe this dataset, not Olist's whole business.
