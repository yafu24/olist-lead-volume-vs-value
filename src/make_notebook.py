"""Generate notebooks/analysis.ipynb (narrative walkthrough). run_all.py then executes it.

Building the notebook from a script keeps it reproducible and reviewable in git.
"""
import nbformat as nbf

from config import ROOT

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
    md("""# Lead volume vs lead value — which marketing channels bring sellers who make money?

**Audience:** Head of Marketing & Head of Sales, Olist (Brazilian marketplace).
**Question:** which acquisition channels produce sellers who actually generate revenue — not just leads — and how should budget and sales effort move?

This notebook walks through the analysis end to end. Every query lives in `sql/`; this notebook runs them against the DuckDB
warehouse (`warehouse/olist.duckdb`, built by `python run_all.py`) and adds the statistics.

**Funnel:** MQL (form fill) → closed deal (new seller) → activation (first sale) → GMV."""),
    code("""import json, sys
from pathlib import Path
import duckdb, numpy as np, pandas as pd
from IPython.display import Image, display, Markdown

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
con = duckdb.connect(str(ROOT / "warehouse" / "olist.duckdb"), read_only=True)
pd.set_option("display.max_columns", 30, "display.width", 200)

def run(sql_file):
    \"\"\"Run one analysis .sql file and return a DataFrame.\"\"\"
    return con.sql((ROOT / "sql" / "03_analysis" / sql_file).read_text(encoding="utf-8")).df()

M = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))
D = M["display"]"""),
    md("""## 1. The data model
Raw CSVs → staging (`sql/01_staging`, typed and cleaned) → a star schema (`sql/02_marts`). The central table is `fct_leads`:
one row per MQL carrying its whole journey (won? when? did the seller sell? how much in the first 90 days?)."""),
    code("""con.sql(\"\"\"select table_name, estimated_size as approx_rows
           from duckdb_tables() where schema_name = 'main' order by table_name\"\"\").df()"""),
    code("""con.sql("select * from params").df()"""),
    md("""### Why only Jan–May 2018 for the headline numbers?
Closed-deal records only start in December 2017. 2017 MQLs therefore look like they almost never convert — a data-collection
artifact. The cohort table makes this visible:"""),
    code("""cohorts = run("06_monthly_cohorts.sql")
cohorts[["cohort_month", "in_analysis_cohort", "mqls", "won", "conversion_rate", "won_within_90d_rate"]]"""),
    md("## 2. Funnel by channel (Q1) — with 95% Wilson confidence intervals"),
    code("""q1 = run("01_funnel_by_channel.sql")
q1[["channel", "mqls", "won", "conversion_rate", "ci_low", "ci_high", "is_low_sample"]]"""),
    md("""The Wilson interval is computed in SQL. As a cross-check, `statsmodels` gives the same bounds:"""),
    code("""from statsmodels.stats.proportion import proportion_confint
lo, hi = proportion_confint(q1["won"], q1["mqls"], method="wilson")
check = q1[["channel", "ci_low", "ci_high"]].assign(py_low=lo.round(4), py_high=hi.round(4))
print("All match:", bool(((check.ci_low - check.py_low).abs() < 1e-3).all() and ((check.ci_high - check.py_high).abs() < 1e-3).all()))
check"""),
    md("""### Is conversion really different across channels? Chi-square test of independence
H0: conversion rate is the same for every channel (channels with ≥100 MQLs)."""),
    code("""from scipy.stats import chi2_contingency
leads = con.sql("select channel, is_won from fct_leads where in_analysis_cohort").df()
big = leads.groupby("channel").filter(lambda g: len(g) >= 100)
table = pd.crosstab(big.channel, big.is_won)
chi2, p, dof, expected = chi2_contingency(table)
print(f"chi2 = {chi2:.1f}, dof = {dof}, p = {p:.2e}, smallest expected cell = {expected.min():.1f}")"""),
    code("""display(Image(str(ROOT / "images" / "03_conversion_by_channel.png")))"""),
    md("## 3. Speed to close (Q2)"),
    code("""run("02_speed_to_close.sql")"""),
    md("""## 4. Seller activation — "closed but never sold" (Q3)
A closed deal costs marketing and sales the same whether or not the seller ever lists a product. This is the stage most
lead-gen reporting never looks at."""),
    code("""q3 = run("03_seller_activation.sql"); q3"""),
    code("""display(Image(str(ROOT / "images" / "04_funnel_activation.png")))"""),
    md("""## 5. What is a lead worth? Revenue per MQL (Q4)
`revenue per MQL (90d) = conversion rate × average 90-day GMV per won seller` — using only sellers who had a full 90 days
before the data ends, so late wins are not penalised. Seller GMV is extremely concentrated, so the robust version caps each
seller at the 99th percentile."""),
    code("""q4 = run("04_revenue_per_lead.sql")
q4[["channel", "mqls", "conversion_rate", "sellers_full_90d", "revenue_per_mql_90d", "top_seller_share_of_gmv_90d",
    "revenue_per_mql_90d_capped", "is_low_sample"]]"""),
    md("""Note the `unknown` channel: uncapped it looks best by far, but one seller provides most of its 90-day GMV
(`top_seller_share_of_gmv_90d`). Capping removes that single-deal effect."""),
    md("### Bootstrap confidence intervals for revenue per MQL (2,000 resamples of leads within each channel)"),
    code("""import stats_checks
df = stats_checks.load_cohort_leads()
cap = stats_checks.gmv_cap()
boot = stats_checks.bootstrap(df, cap)
boot[["channel", "mqls", "revenue_per_mql_90d_capped", "rpm_ci_low", "rpm_ci_high"]]"""),
    code("""p = stats_checks.prob_a_beats_b(df, cap, "paid_search", "social")
print(f"Paid search has higher revenue per MQL than social in {p:.1%} of paired bootstrap resamples")"""),
    code("""display(Image(str(ROOT / "images" / "02_revenue_per_mql.png")))"""),
    md("## 6. Lead volume vs lead value — the headline (Q5)"),
    code("""run("05_volume_vs_value.sql")"""),
    code("""display(Image(str(ROOT / "images" / "01_volume_vs_value.png")))"""),
    md("## 7. Cohort conversion curve (Q6b)"),
    code("""curve = run("06b_cohort_conversion_curve.sql")
curve.pivot(index="cohort_month", columns="months_since_contact", values="cumulative_conversion").style.format("{:.1%}", na_rep="")"""),
    md("## 8. Landing pages (Q7), segments (Q8), sales team (Q9)"),
    code("""run("07_landing_page_performance.sql").head(12)"""),
    code("""seg = run("08_segment_profile.sql")
seg[(seg.dimension.isin(["lead_type", "business_type"])) & (~seg.is_low_sample)]"""),
    code("""run("08b_channel_x_lead_type.sql")"""),
    code("""run("09_sales_team.sql")"""),
    md("""Sales-rep ids only exist on won deals, so this view measures what happens *after* the close (activation, seller value) —
a coaching and lead-routing lens, not a conversion scorecard."""),
    md("## 9. Pareto (Q10)"),
    code("""run("10_pareto.sql")"""),
    code("""run("10b_top_sellers_by_channel.sql")"""),
    md("""## 10. Budget scenario (ASSUMED costs)
The dataset contains no ad spend, so `results/assumptions.csv` holds **assumed, illustrative** costs per lead. The point is the
method: swap in real spend and re-run."""),
    code("""pd.read_csv(ROOT / "results" / "scenario_unit_economics.csv")[
    ["channel", "cost_basis", "assumed_cpl_brl", "cac_per_won_seller", "cac_per_activated_seller", "gmv_90d_per_brl",
     "payback_months_take10", "payback_months_take20"]]"""),
    code("""scen = json.loads((ROOT / "results" / "scenario_summary.json").read_text())
scen["sensitivity"]"""),
    code("""pd.read_csv(ROOT / "results" / "scenario_reallocation.csv")"""),
    code("""display(Image(str(ROOT / "images" / "11_budget_scenario.png")))"""),
    md("## 11. Findings & recommendation (numbers pulled from `results/metrics.json`)"),
    code("""display(Markdown(f\"\"\"
**1. Volume ≠ value.** Social is {D['share_mqls_social']} of MQLs but {D['share_gmv_social']} of expected 90-day GMV.
A paid-search lead is worth {D['rpm_paid_search']} vs {D['rpm_social']} for social ({D['rpm_ratio_paid_vs_social_x']}),
and paid search beat social in {D['prob_paid_beats_social']} of bootstrap resamples.

**2. Half of closed sellers never sell.** {D['never_sold']} of {D['won_sellers_by_end']} sellers won by 31 Aug 2018
({D['never_sold_share']}) never made a sale; only {D['activation_90d']} sold within 90 days of closing.

**3. Value is concentrated in a few sellers and lead types.** The top 10% of won sellers produce {D['top10_gmv_share']} of GMV.
'Online big' sellers average {D['gmv90_online_big']} of 90-day GMV vs {D['gmv90_offline']} for offline sellers.

**Recommendation.** Judge channels on revenue per MQL, not cost per lead. Run a 6–8 week test moving
{D['realloc_share']} of social budget to paid search (illustrative estimate: about {D['realloc_gmv']} more 90-day GMV per quarter,
range {D['realloc_gmv_low']} to {D['realloc_gmv_high']}, under ASSUMED costs); fix untracked lead sources
({D['share_mqls_unknown']} of MQLs have no channel); and add an activation SLA for new sellers.
\"\"\"))"""),
    code("""con.close()"""),
]

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = ROOT / "notebooks" / "analysis.ipynb"
out.parent.mkdir(exist_ok=True)
nbf.write(nb, out)
print(f"wrote {out.relative_to(ROOT)}")
