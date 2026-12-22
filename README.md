<!-- Generated from templates/ by src/render_docs.py. Edit the template, not this file. -->
# Lead Volume vs. Lead Value: which marketing channels bring in sellers who make money?

**Social media brings 17.5% of Olist's seller leads but only 5.8% of the seller sales (90-day GMV) those leads go on to generate. A paid-search lead is worth 4.5× as much as a social lead (R$67.71 vs R$14.96 of 90-day GMV per lead).**

SQL (DuckDB) · Python (pandas, SciPy, statsmodels) · Excel (live-formula scenario model) · Power BI build kit (DAX) · real public data: 8,000 marketing leads joined to ~100k marketplace orders.

![Lead volume vs lead value](images/01_volume_vs_value.png)

---

## TL;DR
- **Lead volume ≠ lead value.** Social and email are 23.3% of leads (1,398 MQLs) but only 8.5% of expected 90-day seller GMV. They convert at 6.3% and 4.0%, against 13.0% for all channels.
- **Paid search is the most valuable lead we can buy more of:** R$67.71 of 90-day GMV per MQL, the highest of any channel (referral is level at R$67.38 but can't be scaled with budget), and 55.2% of its sellers start selling within 90 days (vs 43.7% overall). It beat social in 100.0% of 2,000 bootstrap resamples.
- **Half of the sellers we close never sell.** 380 of 740 sellers won before the data ends (51.4%) never made a single sale. Most lead-gen reporting stops at "closed", so this gap doesn't show up.
- **Recommendation:** stop judging channels on cost per lead. Judge them on **revenue per MQL** and **cost per *activated* seller**. Test moving 20% of social budget to paid search before a full shift, fix lead-source tracking (14.3% of leads have no channel), and give sales an activation target, not just a closing target.

## 1. The business problem
I spent years on the agency side, where channels get judged on what the ad platforms report: leads and cost per lead (CPL). That makes cheap, high-volume channels look great. But a marketplace doesn't earn anything from a lead. It earns a commission when a seller **sells**. A lead that never closes, or a seller who closes and never lists a product, costs as much as a good one and returns nothing.

Olist recruits small businesses to sell on its marketplace. Marketing fills the funnel with MQLs (marketing qualified leads) from ten channels, and sales reps turn some of them into new sellers. The question for the Head of Marketing and the Head of Sales:

> **Which acquisition channels produce sellers who actually generate revenue, not just leads, and how should budget and sales effort be reallocated?**

## 2. Data & approach
Two real public Olist datasets (Kaggle): the **Marketing Funnel** (8,000 MQLs, 842 closed deals) and the **Brazilian E-Commerce** orders (~100k orders). I joined them lead → deal → seller → order items.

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
1. **Analysis cohort = MQLs first contacted Jan–May 2018 (5,998 leads).** Closed-deal records start in Dec 2017, so 2017 leads convert at 0.8%–5.5%, compared with 10.0%–14.5% in 2018. That gap comes from how the data was collected, not from the channels.
2. **GMV is measured over a fixed 90-day window after the deal closed**, using only sellers who had the full 90 days before the order data ends (31 Aug 2018). Sellers won late aren't penalised for having less time to sell.
3. **Each seller's 90-day GMV is capped at the 99th percentile (R$5,406).** The top 10% of sellers produce 80.1% of GMV. One seller alone supplies 59.3% of the "unknown" channel's GMV, and a single lucky deal shouldn't decide a budget.

**Headline metric: revenue per MQL (90d) = conversion rate × average 90-day GMV per won seller.** It's the expected seller GMV one lead from that channel produces. Sellers who never sell count as zero, which is the point.

## 3. Key findings

### Finding 1: The channels that bring the most leads aren't the ones that bring the most value
![Revenue per MQL by channel](images/02_revenue_per_mql.png)
**What I see:** paid search (R$67.71 per lead) and referral (R$67.38) lead the value ranking. Social (R$14.96) and email (R$20.26) sit at the bottom, even though social is the third-largest channel by volume. The bootstrap intervals for paid search (R$42.66–R$95.19) and social (R$6.21–R$26.67) don't overlap.
**Why it matters:** a CPL dashboard would reward social for cheap volume. On value it's a 0.33 lead (1.00 = the average lead).
**What to do:** report revenue per MQL next to CPL in every channel review.

### Finding 2: Social and email leads rarely close
![Conversion by channel](images/03_conversion_by_channel.png)
**What I see:** 6.3% of social and 4.0% of email MQLs become sellers, against 13.0% overall. A chi-square test rules out chance (χ² = 132.1, p < 0.001). Social leads also take longest to close (median 23 days vs 12.5).
**Why it matters:** low conversion means sales reps spend time on leads that don't close.
**What to do:** fix or re-target the main social landing page (LP-003: 495 MQLs, 5.5% conversion) before cutting the channel outright.

### Finding 3: Half of closed sellers never make a sale
![Funnel with activation](images/04_funnel_activation.png)
![Activation by channel](images/05_activation_by_channel.png)
**What I see:** only 43.7% of won sellers make a first sale within 90 days. 380 sellers (51.4%) never sold at all by the end of the data. Paid-search sellers activate most often (55.2%), and activation varies by sales rep from 29.2% to 60.0%.
**Why it matters:** "closed" is where most marketing and sales targets stop, but it isn't where revenue starts. Each never-sold seller is acquisition cost with nothing to show for it.
**What to do:** give sales and onboarding a shared **activation target** (first sale within 90 days), and use the reps with the highest activation rates to coach the rest.

### Finding 4: Value is concentrated in a few sellers and a few seller types
![Pareto](images/09_pareto.png)
![Lead type](images/10_lead_type_value.png)
**What I see:** the top 10% of won sellers generate 80.1% of GMV, and the top 20% generate 92.2%. "Online big" sellers average R$1,632 in their first 90 days, offline sellers R$92. Resellers (R$678) far outsell manufacturers (R$166).
**Why it matters:** with value this concentrated, where a lead comes from matters less than whether it's the right *kind* of business.
**What to do:** score leads by business profile (online presence and size) and route the best ones to the strongest closers.

### Finding 5: Most deals close fast; data before 2018 can't be trusted for conversion
![Cohorts](images/06_cohort_conversion.png)
**What I see:** 70.6% of deals close within 30 days (median 12.5 days). Every 2018 cohort reaches most of its final conversion within two months, and the May 2018 cohort is the weakest.
**What to do:** read a test's conversion result at about 60 days, not 6 months.

## 4. Recommendation and budget scenario
**The dataset has no ad spend, so cost per lead is an ASSUMED, ILLUSTRATIVE input** (`results/assumptions.csv`, e.g. paid search R$100, social R$60). A real team would replace it with actual spend from the ad platforms; the model and the Excel `Scenario_Model` tab recalculate on their own.

![Budget scenario](images/11_budget_scenario.png)

- **Unit economics (assumed costs):** cost per *activated* seller is R$1,223 for paid search vs R$2,128 for social. Each R$ of paid search returns 0.68 of 90-day GMV vs 0.25 for social.
- **The conclusion holds whatever the exact costs are.** Paid search beats social on GMV per R$ unless its CPL is more than 4.5× social's (I assumed 1.7×). With every channel's CPL varied ±50% at once (5,000 random draws), paid search stays ahead of social in 99.7% of cases.
- **Reallocation scenario:** moving 20% of social budget (R$7,567 per quarter) to paid search gives up 126 social MQLs and buys 76 paid-search MQLs. That's about **R$3,237 more 90-day GMV per quarter** (95% bootstrap range R$900 to R$5,553) and about 2.6 more activated sellers.
- **The caveat:** paid search may not scale in a straight line. If the extra leads are only half as valuable (diminishing returns), the gain shrinks to R$675 with a range that includes zero (-R$1,090 to R$2,152). That's why I recommend **a 6–8 week test before a full shift**; the design is in the [executive summary](EXECUTIVE_SUMMARY.md).

![CPL sensitivity](images/12_cpl_sensitivity.png)

The absolute numbers are small because Olist's funnel is small (5,998 MQLs in five months). The method and the direction of the decision are what carry over to a bigger budget.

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
- **Single-touch attribution:** `origin` is one channel per lead. Many sellers probably saw several touchpoints, and 14.3% of leads have no channel at all.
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
