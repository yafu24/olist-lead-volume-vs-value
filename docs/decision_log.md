# Decision log

The judgement calls I made along the way, and why. Format: **decision**, then the reason.
Metric definitions and caveats are in [methodology_and_limitations.md](methodology_and_limitations.md).

## Setup
- **Data is downloaded with `kagglehub`** (`src/get_data.py`). Both datasets are public and need no credentials, so anyone can rebuild the project from scratch.
- **Python 3.12 virtual environment, versions pinned in `requirements.txt`.** Reproducibility.
- **DuckDB as the warehouse.** One file, no server, and the SQL stays close to what you'd write in Postgres, BigQuery or Snowflake.

## Data and cleaning
- **Raw CSVs are loaded as all-text and cast in staging SQL.** Every type conversion is visible in one place.
- **`data_end_date` = 2018-08-31.** Orders run at roughly 6,000 a month until August 2018, then drop to 20 in total for September and October. The last order from a funnel seller is 2018-08-29.
- **Analysis cohort = MQLs first contacted 2018-01-01 to 2018-05-31.** Closed deals only start in December 2017 (the first is 2017-12-05), so 2017 MQLs convert at 0.8–5.5% against 10–14.5% in 2018. That gap comes from how the data was collected, not from channel quality. Full-period numbers are still reported as a robustness check.
- **A missing `origin` is merged into `unknown`,** with a flag kept so the two can be told apart.
- **GMV = item price, excluding freight. Canceled and unavailable orders are excluded.** The usual marketplace definition.
- **`fct_leads` carries seller outcomes (activation, GMV) on the lead row.** Every funnel metric becomes a simple aggregate over one table, which also keeps the Excel formulas and DAX measures short.
- **One `dim_sales_rep` keyed by id, with SDR/SR role flags.** 13 ids appear in both roles, so a role column would duplicate keys.
- **Anonymised labels (REP-01, LP-001).** The hashed ids are unreadable in charts, and the rep view is meant for coaching, not ranking people.

## Analysis
- **Headline value metric = revenue per MQL (90-day GMV, each seller capped at the 99th percentile, R$5,405.77).** The top 10% of sellers make 80% of GMV. One watch seller in the `unknown` channel made about R$74k in 90 days, 59% of that channel's GMV. Uncapped numbers are kept alongside.
- **Revenue per MQL = conversion rate × average 90-day GMV per won seller with a full 90-day window.** Channels whose sellers were won late aren't penalised, and sellers who never sell count as zero.
- **Low-sample flags:** channels under 100 MQLs (funnel) or under 10 full-window sellers (value); landing pages need at least 30 MQLs; segments and reps under 10 sellers are flagged.
- **The sales-team view measures post-close outcomes only.** SR and SDR ids exist only on won deals, so rep-level MQL-to-won conversion can't be computed.
- **`unknown` is treated as a tracking gap, not a channel.** You can't buy more of it, so it's left out of the budget reallocation.

## Scenario model
- **Costs are assumed CPLs in BRL (`results/assumptions.csv`).** The dataset has no spend, so the values are illustrative and labelled as assumed everywhere they appear.
- **Budget only moves between channels flagged `scalable_with_budget`** (paid search, social, display, other publicities) that aren't low-sample. You can't buy more organic, direct, referral or unknown leads per R$. The source and destination channels are picked by the code (lowest and highest GMV per R$), not by hand.
- **Quarterly figures = the 5-month cohort × 3/5.**
- **Diminishing-returns case:** extra leads are valued at 50% of the channel average, shown next to the linear case.
- **Payback = CAC per won seller ÷ (monthly 90-day GMV pace × take rate of 10% or 20%).** Assumes the first-90-day pace continues, so it's approximate.
- **Bootstrap: 2,000 resamples of leads within channel, fixed seeds.** The ranges are reproducible.

## Excel, Power BI and notebook
- **Excel formulas use named ranges (`LD_channel` and so on) over plain cell ranges, not structured table references.** They read well, and the open-source `formulas` package can evaluate them, so the workbook is checked against SQL automatically. The data is still an Excel Table with filters.
- **The P99 cap is an input cell on `Channel_Summary`** (value from SQL), and `gmv_90d_capped` is a formula column. A percentile over a filtered set in Excel needs array formulas that are hard to audit.
- **`src/verify_excel.py` evaluates every formula and compares 85 outputs with the SQL/Python results,** including after changing the take-rate input. It takes about 8 minutes, so `run_all.py --fast` skips it.
- **The scenario model recomputes conversion and activation from counts.** My first version read rates rounded to 4 decimals from CSV and drifted from Excel by up to 0.1%.
- **Power BI: the cohort restriction is a page-level filter, not baked into measures.** The `assumptions` table is disconnected and read with `LOOKUPVALUE`. The `won_date` and `sdr_id` relationships are inactive and used through `USERELATIONSHIP`.
- **The notebook is generated by `src/make_notebook.py` and executed with nbconvert.** It can't go stale against the SQL.
- **Write-ups are templates (`templates/`) filled from `results/metrics.json` by `src/render_docs.py`.** `src/check_numbers.py` fails the build if a percentage, R$ amount, multiple or thousands figure in a write-up isn't in `metrics.json` or a documented parameter.

## Reproducibility fixes
- **Bootstrap made deterministic.** DuckDB returns rows in parallel-scan order, so resampling by index gave slightly different intervals on each run. Lead queries now `ORDER BY mql_id`, and every analysis query has a tie-breaker. Two full rebuilds produce byte-identical `results/`.
- **Activation chart colours.** Social and email were orange ("under-delivers") on a chart where they sit at the average. Only paid search is highlighted now.

## Known issues
- One closed deal has `won_date` before `first_contact_date`. It's flagged (`flag_won_before_contact`) and excluded from days-to-close statistics.
- DuckDB 2.0 removed `Relation.fetchone()`, so the code uses `fetchall()` / `.df()`.
- The Power BI report file (`.pbix`) isn't in the repo. `powerbi/` holds the model tables, the DAX measures and a build guide; the page previews in `images/pbi_page*.png` are layout mock-ups drawn with matplotlib.
- `verify_excel.py` is slow (about 8 minutes).
