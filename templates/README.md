# Lead Volume vs. Lead Value: which marketing channels bring in sellers who make money?

**Social media brings {{share_mqls_social}} of Olist's seller leads but only {{share_gmv_social}} of the seller sales (90-day GMV) those leads go on to generate. A paid-search lead is worth {{rpm_ratio_paid_vs_social_x}} as much as a social lead ({{rpm_paid_search}} vs {{rpm_social}} of 90-day GMV per lead).**

SQL (DuckDB) · Python (pandas, SciPy, statsmodels) · Excel (live-formula scenario model) · Power BI build kit (DAX) · real public data: 8,000 marketing leads joined to ~100k marketplace orders.

![Lead volume vs lead value](images/01_volume_vs_value.png)

---

## TL;DR
- **Lead volume ≠ lead value.** Social and email are {{social_email_share_mqls}} of leads ({{social_email_mqls}} MQLs) but only {{social_email_share_gmv}} of expected 90-day seller GMV. They convert at {{conv_social}} and {{conv_email}}, against {{cohort_conversion}} for all channels.
- **Paid search is the most valuable lead we can buy more of:** {{rpm_paid_search}} of 90-day GMV per MQL, the highest of any channel (referral is level at {{rpm_referral}} but can't be scaled with budget), and {{act90_paid_search}} of its sellers start selling within 90 days (vs {{activation_90d}} overall). It beat social in {{prob_paid_beats_social}} of 2,000 bootstrap resamples.
- **Half of the sellers we close never sell.** {{never_sold}} of {{won_sellers_by_end}} sellers won before the data ends ({{never_sold_share}}) never made a single sale. Most lead-gen reporting stops at "closed", so this gap doesn't show up.
- **Recommendation:** stop judging channels on cost per lead. Judge them on **revenue per MQL** and **cost per *activated* seller**. Test moving {{realloc_share}} of social budget to paid search before a full shift, fix lead-source tracking ({{share_mqls_unknown}} of leads have no channel), and give sales an activation target, not just a closing target.

## 1. The business problem
I spent years on the agency side, where channels get judged on what the ad platforms report: leads and cost per lead (CPL). That makes cheap, high-volume channels look great. But a marketplace doesn't earn anything from a lead. It earns a commission when a seller **sells**. A lead that never closes, or a seller who closes and never lists a product, costs as much as a good one and returns nothing.

Olist recruits small businesses to sell on its marketplace. Marketing fills the funnel with MQLs (marketing qualified leads) from ten channels, and sales reps turn some of them into new sellers. The question for the Head of Marketing and the Head of Sales:

> **Which acquisition channels produce sellers who actually generate revenue, not just leads, and how should budget and sales effort be reallocated?**

## 2. Data & approach
Two real public Olist datasets (Kaggle): the **Marketing Funnel** (8,000 MQLs, {{won_total_raw}} closed deals) and the **Brazilian E-Commerce** orders (~100k orders). I joined them lead → deal → seller → order items.

```mermaid
flowchart LR
    A["MQL<br/>(form fill, by channel)"] -->|mql_id| B["Closed deal<br/>(new seller)"]
    B -->|seller_id| C["Order items<br/>(what they sold)"]
    C --> D["GMV<br/>first 90 / 180 days"]
```

```mermaid
erDiagram
    fct_leads }o--|| dim_channel : channel
    fct_leads }o--|| dim_date : first_contact_date
    fct_leads }o--|| dim_landing_page : landing_page_id
    fct_leads }o--o| dim_seller : seller_id
    fct_leads }o--o| dim_sales_rep : sr_id
    fct_seller_sales }o--|| dim_seller : seller_id
    fct_seller_sales }o--|| dim_date : order_purchase_date
    fct_seller_sales }o--|| dim_channel : channel
```

**Pipeline:** raw CSVs → `sql/01_staging` (typing, cleaning, flags) → `sql/02_marts` (star schema) → `sql/03_analysis` (13 queries, one business question each) → Python stats and scenario model → `results/metrics.json` → charts, Excel, Power BI kit, and these write-ups. 30 pytest data-quality tests guard the model.

**Three rules that make the comparison fair** (details in [methodology](docs/methodology_and_limitations.md)):
1. **Analysis cohort = MQLs first contacted Jan–May 2018 ({{cohort_mqls}} leads).** Closed-deal records start in Dec 2017, so 2017 leads convert at {{conversion_2017_min}}–{{conversion_2017_max}}, compared with {{conversion_2018_min}}–{{conversion_2018_max}} in 2018. That gap comes from how the data was collected, not from the channels.
2. **GMV is measured over a fixed 90-day window after the deal closed**, using only sellers who had the full 90 days before the order data ends (31 Aug 2018). Sellers won late aren't penalised for having less time to sell.
3. **Each seller's 90-day GMV is capped at the 99th percentile ({{gmv_cap_p99}}).** The top 10% of sellers produce {{top10_gmv_share}} of GMV. One seller alone supplies {{top_seller_share_unknown}} of the "unknown" channel's GMV, and a single lucky deal shouldn't decide a budget.

**Headline metric: revenue per MQL (90d) = conversion rate × average 90-day GMV per won seller.** It's the expected seller GMV one lead from that channel produces. Sellers who never sell count as zero, which is the point.

## 3. Key findings

### Finding 1: The channels that bring the most leads aren't the ones that bring the most value
![Revenue per MQL by channel](images/02_revenue_per_mql.png)
**What I see:** paid search ({{rpm_paid_search}} per lead) and referral ({{rpm_referral}}) lead the value ranking. Social ({{rpm_social}}) and email ({{rpm_email}}) sit at the bottom, even though social is the third-largest channel by volume. The bootstrap intervals for paid search ({{rpm_ci_low_paid_search}}–{{rpm_ci_high_paid_search}}) and social ({{rpm_ci_low_social}}–{{rpm_ci_high_social}}) don't overlap.
**Why it matters:** a CPL dashboard would reward social for cheap volume. On value it's a {{value_index_social}} lead (1.00 = the average lead).
**What to do:** report revenue per MQL next to CPL in every channel review.

### Finding 2: Social and email leads rarely close
![Conversion by channel](images/03_conversion_by_channel.png)
**What I see:** {{conv_social}} of social and {{conv_email}} of email MQLs become sellers, against {{cohort_conversion}} overall. A chi-square test rules out chance (χ² = {{chi2}}, p {{chi2_p}}). Social leads also take longest to close (median {{median_days_social}} days vs {{median_days_to_close}}).
**Why it matters:** low conversion means sales reps spend time on leads that don't close.
**What to do:** fix or re-target the main social landing page ({{lp_social_main_label}}: {{lp_social_main_mqls}} MQLs, {{lp_social_main_conv}} conversion) before cutting the channel outright.

### Finding 3: Half of closed sellers never make a sale
![Funnel with activation](images/04_funnel_activation.png)
![Activation by channel](images/05_activation_by_channel.png)
**What I see:** only {{activation_90d}} of won sellers make a first sale within 90 days. {{never_sold}} sellers ({{never_sold_share}}) never sold at all by the end of the data. Paid-search sellers activate most often ({{act90_paid_search}}), and activation varies by sales rep from {{rep_act90_min}} to {{rep_act90_max}}.
**Why it matters:** "closed" is where most marketing and sales targets stop, but it isn't where revenue starts. Each never-sold seller is acquisition cost with nothing to show for it.
**What to do:** give sales and onboarding a shared **activation target** (first sale within 90 days), and use the reps with the highest activation rates to coach the rest.

### Finding 4: Value is concentrated in a few sellers and a few seller types
![Pareto](images/09_pareto.png)
![Lead type](images/10_lead_type_value.png)
**What I see:** the top 10% of won sellers generate {{top10_gmv_share}} of GMV, and the top 20% generate {{top20_gmv_share}}. "Online big" sellers average {{gmv90_online_big}} in their first 90 days, offline sellers {{gmv90_offline}}. Resellers ({{gmv90_reseller}}) far outsell manufacturers ({{gmv90_manufacturer}}).
**Why it matters:** with value this concentrated, where a lead comes from matters less than whether it's the right *kind* of business.
**What to do:** score leads by business profile (online presence and size) and route the best ones to the strongest closers.

### Finding 5: Most deals close fast; data before 2018 can't be trusted for conversion
![Cohorts](images/06_cohort_conversion.png)
**What I see:** {{share_closed_30d}} of deals close within 30 days (median {{median_days_to_close}} days). Every 2018 cohort reaches most of its final conversion within two months, and the May 2018 cohort is the weakest.
**What to do:** read a test's conversion result at about 60 days, not 6 months.

## 4. Recommendation and budget scenario
**The dataset has no ad spend, so cost per lead is an ASSUMED, ILLUSTRATIVE input** (`results/assumptions.csv`, e.g. paid search R$100, social R$60). A real team would replace it with actual spend from the ad platforms; the model and the Excel `Scenario_Model` tab recalculate on their own.

![Budget scenario](images/11_budget_scenario.png)

- **Unit economics (assumed costs):** cost per *activated* seller is {{cac_act_paid_search}} for paid search vs {{cac_act_social}} for social. Each R$ of paid search returns {{gmv_per_brl_paid_search}} of 90-day GMV vs {{gmv_per_brl_social}} for social.
- **The conclusion holds whatever the exact costs are.** Paid search beats social on GMV per R$ unless its CPL is more than {{breakeven_cpl_ratio_x}} social's (I assumed {{assumed_cpl_ratio_x}}). With every channel's CPL varied ±50% at once (5,000 random draws), paid search stays ahead of social in {{joint_paid_beats_social}} of cases.
- **Reallocation scenario:** moving {{realloc_share}} of social budget ({{realloc_budget}} per quarter) to paid search gives up {{realloc_mqls_lost}} social MQLs and buys {{realloc_mqls_gained}} paid-search MQLs. That's about **{{realloc_gmv}} more 90-day GMV per quarter** (95% bootstrap range {{realloc_gmv_low}} to {{realloc_gmv_high}}) and about {{realloc_act}} more activated sellers.
- **The caveat:** paid search may not scale in a straight line. If the extra leads are only half as valuable (diminishing returns), the gain shrinks to {{realloc_dr_gmv}} with a range that includes zero ({{realloc_dr_gmv_low}} to {{realloc_dr_gmv_high}}). That's why I recommend **a 6–8 week test before a full shift**; the design is in the [executive summary](EXECUTIVE_SUMMARY.md).

![CPL sensitivity](images/12_cpl_sensitivity.png)

The absolute numbers are small because Olist's funnel is small ({{cohort_mqls}} MQLs in five months). The method and the direction of the decision are what carry over to a bigger budget.

## 5. Tools and skills demonstrated
| Area | What I did |
|---|---|
| **SQL** | Staging → star-schema marts → 13 analysis queries in portable SQL: CTEs, window functions (`RANK`, `ROW_NUMBER`, `NTILE`, `LAG`, running `SUM`), `ROLLUP`, conditional aggregation, `PERCENTILE_CONT`, cohort triangle, Wilson intervals in SQL |
| **Python** | pandas, DuckDB, a reproducible pipeline (`run_all.py`), pytest data-quality tests, matplotlib charts with takeaway titles |
| **Statistics** | Wilson CIs, chi-square test, bootstrap CIs and paired comparisons, winsorising, sensitivity analysis |
| **Excel** | Live-formula workbook: `COUNTIFS`/`SUMIFS`/`AVERAGEIFS`/`INDEX-MATCH`/`SUMPRODUCT`/`RANK`, named ranges, input cells with data validation, colour scales, cohort heat map. Formulas verified against SQL (85/85 checks) |
| **Power BI** | Star-schema model, 30 DAX measures (`CALCULATE`, `USERELATIONSHIP`, `RANKX`, `REMOVEFILTERS`, `PERCENTILEX.INC`, what-if parameters), theme, and a page-by-page build guide in [`powerbi/`](powerbi). The `.pbix` isn't in the repo; `images/pbi_page*.png` are layout mock-ups |
| **Marketing analytics** | Funnel and activation analysis, revenue per lead, CAC, payback, budget reallocation, test design |

## 6. Limitations and what I'd do with more data
- **No real spend data:** costs are assumed. With actual spend per channel, CAC and payback become real numbers rather than scenarios.
- **Single-touch attribution:** `origin` is one channel per lead. Many sellers probably saw several touchpoints, and {{share_mqls_unknown}} of leads have no channel at all.
- **Short window:** orders stop in Aug 2018, so I can measure 90-day value well, 180-day value only for early wins, and lifetime value not at all.
- **Correlation, not causation:** channels attract different kinds of businesses. A controlled test is the only way to know what shifting budget actually does.
- **Small samples:** display, other publicities and "other" have too few sellers to judge, and they're flagged everywhere.
- **GMV is not profit:** with seller margins or Olist's real take rate, I'd model contribution margin rather than GMV.

Full list: [docs/methodology_and_limitations.md](docs/methodology_and_limitations.md). Why I made each call: [docs/decision_log.md](docs/decision_log.md).

## 7. How to reproduce
```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python run_all.py --fast          # downloads the data via kagglehub if data/raw/ is empty, rebuilds everything
python run_all.py                 # same, plus ~8 min Excel formula verification
```

## 8. Repo structure
```
├── README.md · EXECUTIVE_SUMMARY.md · run_all.py · requirements.txt · LICENSE
├── sql/01_staging · sql/02_marts · sql/03_analysis   ← the SQL (start here)
├── src/                 Python pipeline (load, build, stats, scenario, charts, Excel, Power BI export, doc rendering)
├── tests/               pytest data-quality tests
├── notebooks/analysis.ipynb   executed narrative walkthrough
├── results/             query outputs, assumptions.csv, metrics.json (every headline number)
├── images/              charts + Power BI page mock-ups
├── excel/Olist_Channel_Analysis.xlsx
├── powerbi/             model CSVs, DAX_measures.md, relationships.md, theme.json, BUILD_GUIDE.md
├── docs/                data dictionary, data profile, methodology & limitations, decision log
└── templates/           source of the write-ups (numbers filled from metrics.json)
```

Where to look first, depending on what you care about:
- **The business answer:** [EXECUTIVE_SUMMARY.md](EXECUTIVE_SUMMARY.md) (one-page memo).
- **The SQL:** [`sql/03_analysis/`](sql/03_analysis), starting with `04_revenue_per_lead.sql`. The data model is in [`sql/02_marts/`](sql/02_marts).
- **The judgement calls:** [docs/decision_log.md](docs/decision_log.md).
- **The full walkthrough:** [notebooks/analysis.ipynb](notebooks/analysis.ipynb).

## About
Built by **Yafet Berhane** ([@yafu24](https://github.com/yafu24)). Code and write-ups are MIT-licensed; see [LICENSE](LICENSE).

*Data: [Olist Marketing Funnel](https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist) and [Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) public datasets (CC BY-NC-SA 4.0). Currency: Brazilian reais (R$). Independent portfolio case study, not affiliated with Olist.*
