"""All matplotlib charts for the README / report (images/*.png).

Style rules: one accent colour for the "value" story (blue), one for the
"waste" story (orange), grey for everything else; takeaway titles built from
results/metrics.json (never typed by hand); labelled axes with units.
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mtick  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from config import IMAGES, RESULTS  # noqa: E402

BLUE, ORANGE, GREY, LIGHT_GREY = "#257de0", "#f47230", "#9a9a9a", "#d9d9d9"
TEXT, TEXT2 = "#191919", "#666666"
SEQ = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
LABEL = {"organic_search": "Organic search", "paid_search": "Paid search", "social": "Social",
         "unknown": "Unknown (untracked)", "direct_traffic": "Direct traffic", "email": "Email",
         "referral": "Referral", "other": "Other", "display": "Display", "other_publicities": "Other publicities"}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "axes.titlesize": 14, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.labelcolor": TEXT2, "axes.edgecolor": LIGHT_GREY,
    "axes.spines.top": False, "axes.spines.right": False, "xtick.color": TEXT2, "ytick.color": TEXT2,
    "axes.grid": True, "grid.color": "#eeeeee", "grid.linewidth": 0.8, "axes.axisbelow": True,
    "figure.dpi": 110, "text.parse_math": False, "savefig.dpi": 160, "savefig.bbox": "tight", "legend.frameon": False,
})

M = json.loads((RESULTS / "metrics.json").read_text(encoding="utf-8"))
D = M["display"]


def res(name):
    return pd.read_csv(RESULTS / f"{name}.csv")


def subtitle(ax, text):
    ax.text(0, 1.02, text, transform=ax.transAxes, color=TEXT2, fontsize=10, va="bottom")


def save(fig, name):
    IMAGES.mkdir(exist_ok=True)
    fig.savefig(IMAGES / name, facecolor="white")
    plt.close(fig)
    print(f"  images/{name}")


def accent(ch):
    if ch == "paid_search":
        return BLUE
    if ch in ("social", "email"):
        return ORANGE
    return GREY


# ---------------------------------------------------------------- 1 headline
def volume_vs_value(ax=None):
    q5 = res("05_volume_vs_value").sort_values("share_of_mqls")
    own = ax is None
    if own:
        fig, ax = plt.subplots(figsize=(10, 6))
    y = np.arange(len(q5))
    h = 0.38
    ax.barh(y + h / 2, q5["share_of_mqls"], h, color=LIGHT_GREY, label="Share of MQLs (lead volume)")
    ax.barh(y - h / 2, q5["share_of_expected_gmv_90d"], h, color=[accent(c) if c != "unknown" else GREY for c in q5.channel],
            label="Share of expected 90-day GMV (lead value)")
    for yi, a, b in zip(y, q5["share_of_mqls"], q5["share_of_expected_gmv_90d"]):
        ax.text(a + 0.004, yi + h / 2, f"{a:.1%}", va="center", fontsize=9, color=TEXT2)
        ax.text(b + 0.004, yi - h / 2, f"{b:.1%}", va="center", fontsize=9, color=TEXT)
    ax.set_yticks(y, [LABEL[c] for c in q5.channel])
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(1, 0))
    ax.set_xlabel("Share of Jan–May 2018 total (%)")
    ax.grid(axis="y", visible=False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=LIGHT_GREY, label="Share of MQLs (lead volume)"),
                       Patch(color=BLUE, label="Share of expected 90-day GMV — over-delivers"),
                       Patch(color=GREY, label="Share of expected 90-day GMV"),
                       Patch(color=ORANGE, label="Share of expected 90-day GMV — under-delivers")],
              loc="lower right", fontsize=9)
    if own:
        ax.set_title(f"Social brings {D['share_mqls_social']} of leads but only {D['share_gmv_social']} of the value",
                     pad=22)
        subtitle(ax, "Grey = share of MQLs. Coloured = share of expected 90-day seller GMV (P99-capped). "
                     "Blue = over-delivers, orange = under-delivers.")
        save(fig, "01_volume_vs_value.png")


# ---------------------------------------------------------------- 2 revenue per MQL with CI
def revenue_per_mql(ax=None):
    b = res("bootstrap_revenue_per_mql")
    q4 = res("04_revenue_per_lead")[["channel", "is_low_sample"]]
    b = b.merge(q4, on="channel").sort_values("revenue_per_mql_90d_capped")
    own = ax is None
    if own:
        fig, ax = plt.subplots(figsize=(10, 6))
    y = np.arange(len(b))
    for yi, r in zip(y, b.itertuples()):
        col = accent(r.channel) if not r.is_low_sample else LIGHT_GREY
        ax.plot([r.rpm_ci_low, r.rpm_ci_high], [yi, yi], color=col, lw=2, alpha=0.6, solid_capstyle="round")
        ax.plot(r.revenue_per_mql_90d_capped, yi, "o", ms=9, color=col, mec="white", mew=1.5)
        lab = f"R${r.revenue_per_mql_90d_capped:,.2f}" + ("  (low sample)" if r.is_low_sample else "")
        ax.text(r.rpm_ci_high + 2, yi, lab, va="center", fontsize=9, color=TEXT)
    avg = M["values"]["avg_rpm"]
    ax.axvline(avg, color=TEXT2, lw=1, ls="--")
    ax.text(avg + 1, -0.45, f"average lead {D['avg_rpm']}", color=TEXT2, fontsize=9)
    ax.set_yticks(y, [LABEL[c] for c in b.channel])
    ax.set_xlabel("Expected 90-day seller GMV per MQL (BRL) — dot = estimate, line = 95% bootstrap interval")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(left=0)
    if own:
        ax.set_title(f"A paid-search lead is worth {D['rpm_ratio_paid_vs_social_x']} a social lead "
                     f"({D['rpm_paid_search']} vs {D['rpm_social']})", pad=22)
        subtitle(ax, "Revenue per MQL = conversion rate × average 90-day GMV per won seller (seller GMV capped at P99). "
                     "2,000 bootstrap resamples.")
        save(fig, "02_revenue_per_mql.png")


# ---------------------------------------------------------------- 3 conversion with Wilson CI
def conversion_ci():
    q1 = res("01_funnel_by_channel")
    q1 = q1[q1.is_total == 0].sort_values("conversion_rate")
    fig, ax = plt.subplots(figsize=(10, 6))
    y = np.arange(len(q1))
    for yi, r in zip(y, q1.itertuples()):
        col = LIGHT_GREY if r.is_low_sample else accent(r.channel)
        ax.plot([r.ci_low, r.ci_high], [yi, yi], color=col, lw=2, alpha=0.6)
        ax.plot(r.conversion_rate, yi, "o", ms=9, color=col, mec="white", mew=1.5)
        ax.text(r.ci_high + 0.004, yi, f"{r.conversion_rate:.1%}  (n={int(r.mqls):,})", va="center", fontsize=9)
    avg = M["values"]["cohort_conversion"]
    ax.axvline(avg, color=TEXT2, lw=1, ls="--")
    ax.text(avg + 0.002, -0.45, f"all channels {D['cohort_conversion']}", color=TEXT2, fontsize=9)
    ax.set_yticks(y, [LABEL[c] for c in q1.channel])
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(1, 0))
    ax.set_xlabel("MQL → closed-deal conversion rate (%) — line = 95% Wilson interval")
    ax.grid(axis="y", visible=False)
    ax.set_title(f"Social ({D['conv_social']}) and email ({D['conv_email']}) convert at under half the "
                 f"{D['cohort_conversion']} average", pad=22)
    subtitle(ax, f"MQLs first contacted Jan–May 2018 (n={D['cohort_mqls']}). Light grey = fewer than 100 MQLs.")
    save(fig, "03_conversion_by_channel.png")


# ---------------------------------------------------------------- 4 funnel + activation
def funnel(ax=None):
    v = M["values"]
    stages = ["MQLs", "Closed deals\n(won sellers)", "Won by\n31 Aug 2018", "Made ≥1 sale\nby 31 Aug 2018"]
    vals = [v["cohort_mqls"], v["cohort_won"], v["won_sellers_by_end"], v["won_sellers_by_end"] - v["never_sold"]]
    own = ax is None
    if own:
        fig, ax = plt.subplots(figsize=(10, 5.5))
    cols = [LIGHT_GREY, "#9dc8f7", "#6aabf1", BLUE]
    bars = ax.bar(stages, vals, color=cols, width=0.6)
    for bb, val in zip(bars, vals):
        ax.text(bb.get_x() + bb.get_width() / 2, val + 80, f"{val:,}", ha="center", fontsize=11, color=TEXT, weight="bold")
    ax.set_ylabel("Count")
    ax.grid(axis="x", visible=False)
    ax.annotate(f"{D['never_sold']} sellers ({D['never_sold_share']})\nnever sold anything",
                xy=(3, vals[3] + 300), xytext=(2.3, 3000), fontsize=10, color=ORANGE,
                arrowprops=dict(arrowstyle="->", color=ORANGE))
    if own:
        ax.set_title(f"{D['never_sold_share_round']} of the sellers we closed never made a single sale", pad=22)
        subtitle(ax, "Analysis cohort: MQLs first contacted Jan–May 2018. Orders observed to 31 Aug 2018.")
        save(fig, "04_funnel_activation.png")


def activation_by_channel():
    q3 = res("03_seller_activation")
    q3 = q3[(q3.is_total == 0) & (q3.won_with_full_90d >= 10)].sort_values("activation_rate_90d")
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.barh([LABEL[c] for c in q3.channel], q3.activation_rate_90d,
            color=[BLUE if c == "paid_search" else GREY for c in q3.channel], height=0.6)
    for i, r in enumerate(q3.itertuples()):
        ax.text(r.activation_rate_90d + 0.005, i, f"{r.activation_rate_90d:.1%}  ({int(r.activated_90d)}/{int(r.won_with_full_90d)})",
                va="center", fontsize=9)
    avg = M["values"]["activation_90d"]
    ax.axvline(avg, color=TEXT2, ls="--", lw=1)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(1, 0))
    ax.set_xlim(0, 0.75)
    ax.set_xlabel("Won sellers with a first sale within 90 days of closing (%)")
    ax.grid(axis="y", visible=False)
    ax.set_title(f"Paid search sellers activate most often ({D['act90_paid_search']} vs {D['activation_90d']} overall)", pad=22)
    subtitle(ax, "Only sellers won by 3 Jun 2018 (full 90-day window). Channels with ≥10 such sellers. Dashed line = all channels.")
    save(fig, "05_activation_by_channel.png")


# ---------------------------------------------------------------- 6 cohorts
def cohort_heatmap(ax=None):
    c = res("06b_cohort_conversion_curve").pivot(index="cohort_month", columns="months_since_contact",
                                                  values="cumulative_conversion")
    own = ax is None
    if own:
        fig, ax = plt.subplots(figsize=(10, 4.8))
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("seq", SEQ)
    im = ax.imshow(c.values, cmap=cmap, vmin=0, vmax=0.15, aspect="auto")
    for i in range(c.shape[0]):
        for j in range(c.shape[1]):
            val = c.values[i, j]
            if not np.isnan(val):
                ax.text(j, i, f"{val:.1%}", ha="center", va="center", fontsize=10,
                        color="white" if val > 0.09 else TEXT)
    ax.set_xticks(range(c.shape[1]), [f"M{m}" for m in c.columns])
    ax.set_yticks(range(c.shape[0]), c.index)
    ax.set_xlabel("Months since first contact (M0 = same calendar month)")
    ax.set_ylabel("First-contact cohort")
    ax.grid(False)
    if own:
        fig.colorbar(im, ax=ax, format=mtick.PercentFormatter(1, 0), label="Cumulative conversion")
        ax.set_title("Most deals close within two months; the May 2018 cohort is clearly weaker", pad=22)
        subtitle(ax, "Cumulative share of each monthly MQL cohort that has become a closed deal.")
        save(fig, "06_cohort_conversion.png")


def cohort_trend():
    q6 = res("06_monthly_cohorts")
    q6 = q6[q6.mqls >= 100]
    fig, ax = plt.subplots(figsize=(10, 4.8))
    x = range(len(q6))
    cols = [BLUE if f else LIGHT_GREY for f in q6.in_analysis_cohort]
    ax.bar(x, q6.won_within_90d_rate, color=cols, width=0.6)
    for xi, r in zip(x, q6.itertuples()):
        ax.text(xi, r.won_within_90d_rate + 0.003, f"{r.won_within_90d_rate:.1%}", ha="center", fontsize=9)
    ax.set_xticks(list(x), q6.cohort_month, rotation=0, fontsize=9)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(1, 0))
    ax.set_ylabel("MQLs won within 90 days of first contact (%)")
    ax.grid(axis="x", visible=False)
    ax.set_title(f"2017 leads barely convert (at most {D['conversion_2017_max']} ever close) because deal tracking starts Dec 2017",
                 pad=22, fontsize=13)
    subtitle(ax, "Grey = excluded from headline metrics (data-collection artifact). Blue = analysis cohort, Jan–May 2018.")
    save(fig, "07_cohort_trend.png")


# ---------------------------------------------------------------- 8 days to close
def days_to_close(ax=None):
    q2 = res("02_speed_to_close")
    q2 = q2[(q2.dimension == "channel") & (~q2.is_low_sample)].sort_values("median_days", ascending=False)
    own = ax is None
    if own:
        fig, ax = plt.subplots(figsize=(10, 5))
    y = np.arange(len(q2))
    ax.barh(y, q2.p75_days, color=LIGHT_GREY, height=0.6, label="75th percentile")
    ax.barh(y, q2.median_days, color=[accent(c) for c in q2.dimension_value], height=0.6, label="Median")
    for yi, r in zip(y, q2.itertuples()):
        ax.text(r.p75_days + 0.8, yi, f"median {r.median_days:g} · P75 {r.p75_days:g}", va="center", fontsize=9)
    ax.set_yticks(y, [LABEL[c] for c in q2.dimension_value])
    ax.set_xlabel("Days from first contact to closed deal")
    ax.grid(axis="y", visible=False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=GREY, label="Median (coloured bar)"), Patch(color=LIGHT_GREY, label="75th percentile")],
              loc="upper right", fontsize=9)
    ax.set_xlim(0, q2.p75_days.max() * 1.35)
    if own:
        ax.set_title(f"Social leads take longest to close (median {D['median_days_social']} days vs "
                     f"{D['median_days_to_close']} overall)", pad=22)
        subtitle(ax, f"Won deals, Jan–May 2018 cohort. {D['share_closed_30d']} of all deals close within 30 days.")
        save(fig, "08_days_to_close.png")


# ---------------------------------------------------------------- 9 pareto
def pareto(ax=None):
    q10 = res("10_pareto")
    own = ax is None
    if own:
        fig, ax = plt.subplots(figsize=(10, 5))
    x = q10.decile * 10
    ax.bar(x, q10.share_of_gmv, width=7, color=[BLUE if d <= 2 else LIGHT_GREY for d in q10.decile],
           label="Share of GMV in decile")
    ax.plot(x, q10.cumulative_share_of_gmv, color=TEXT, marker="o", ms=6, lw=2, label="Cumulative share")
    for xi, cs in zip(x[:3], q10.cumulative_share_of_gmv[:3]):
        ax.text(xi, cs + 0.035, f"{cs:.0%}", ha="center", fontsize=10)
    ax.set_xticks(x, [f"{int(v)}%" for v in x], fontsize=9)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(1, 0))
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("Share of funnel-seller GMV to 31 Aug 2018 (%)")
    ax.set_xlabel("Top X% of won sellers, ranked by GMV (deciles)")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="center right", fontsize=9)
    if own:
        ax.set_title(f"The top 10% of won sellers generate {D['top10_gmv_share']} of their GMV", pad=22)
        subtitle(ax, f"All {D['sellers_in_pareto']} sellers won from the Jan–May 2018 cohort, including those with zero sales.")
        save(fig, "09_pareto.png")


# ---------------------------------------------------------------- 10 lead type
def lead_type_value(ax=None):
    q8 = res("08_segment_profile")
    q8 = q8[(q8.dimension == "lead_type") & (~q8.is_low_sample)].sort_values("gmv_90d_per_seller")
    own = ax is None
    if own:
        fig, ax = plt.subplots(figsize=(10, 5))
    cols = [BLUE if v == "online_big" else (ORANGE if v in ("offline", "industry") else GREY) for v in q8.dimension_value]
    ax.barh(q8.dimension_value.str.replace("_", " "), q8.gmv_90d_per_seller, color=cols, height=0.6)
    for i, r in enumerate(q8.itertuples()):
        ax.text(r.gmv_90d_per_seller + 15, i, f"R${r.gmv_90d_per_seller:,.0f} · {r.activation_rate_90d:.0%} activate · n={r.sellers_full_90d}",
                va="center", fontsize=9)
    ax.set_xlabel("Average 90-day GMV per won seller (BRL, incl. sellers with no sales)")
    ax.set_xlim(0, q8.gmv_90d_per_seller.max() * 1.6)
    ax.grid(axis="y", visible=False)
    if own:
        ax.set_title(f"'Online big' sellers are worth {D['gmv90_online_big']} in 90 days; offline sellers {D['gmv90_offline']}",
                     pad=22)
        subtitle(ax, "Lead type is captured by sales at close. Won sellers with a full 90-day window; groups with ≥10 sellers. "
                     "Uncapped average (includes the single largest seller).")
        save(fig, "10_lead_type_value.png")


# ---------------------------------------------------------------- 11 scenario
def scenario():
    s = res("scenario_reallocation")
    fig, ax = plt.subplots(figsize=(10, 5))
    w = 0.36
    for i, (eff, col, lab) in enumerate([(1.0, BLUE, "Linear (new leads as good as today's)"),
                                         (0.5, GREY, "Diminishing returns (new leads 50% as valuable)")]):
        d = s[s.marginal_efficiency == eff]
        x = np.arange(len(d)) + (i - 0.5) * w
        ax.bar(x, d.delta_gmv_90d_brl, w, color=col, label=lab)
        ax.errorbar(x, d.delta_gmv_90d_brl, yerr=[d.delta_gmv_90d_brl - d.delta_gmv_low, d.delta_gmv_high - d.delta_gmv_90d_brl],
                    fmt="none", ecolor=TEXT, capsize=3, lw=1)
    ax.axhline(0, color=TEXT2, lw=1)
    ax.set_xticks(range(4), [f"Move {int(v*100)}%\n(R${b:,.0f}/qtr)" for v, b in
                             zip(s.budget_shift_share.unique(), s.drop_duplicates("budget_shift_share").budget_moved_per_quarter_brl)])
    ax.set_ylabel("Change in 90-day GMV per quarter (BRL)")
    ax.grid(axis="x", visible=False)
    ax.legend(fontsize=9, loc="upper left")
    ax.set_title(f"Moving {D['realloc_share']} of social budget to paid search: about {D['realloc_gmv']} more GMV per quarter",
                 pad=22)
    subtitle(ax, "ASSUMED, ILLUSTRATIVE costs (results/assumptions.csv). Error bars = 95% bootstrap range. "
                 "Grey bars show why we test before shifting.")
    save(fig, "11_budget_scenario.png")


def sensitivity(ax=None):
    ue = res("scenario_unit_economics")
    ue = ue[~ue.is_low_sample].sort_values("gmv_90d_per_brl")
    own = ax is None
    if own:
        fig, ax = plt.subplots(figsize=(10, 5))
    y = np.arange(len(ue))
    lo, hi = ue.gmv_90d_per_brl / 1.5, ue.gmv_90d_per_brl / 0.5
    for yi, r, l, h in zip(y, ue.itertuples(), lo, hi):
        col = accent(r.channel)
        ax.plot([l, h], [yi, yi], color=col, lw=6, alpha=0.35, solid_capstyle="butt")
        ax.plot(r.gmv_90d_per_brl, yi, "|", ms=16, mew=3, color=col)
        ax.text(h + 0.05, yi, f"{r.gmv_90d_per_brl:.2f} (CPL R${r.assumed_cpl_brl:.0f})", va="center", fontsize=9)
    ax.set_yticks(y, [LABEL[c] for c in ue.channel])
    ax.set_xlabel("Expected 90-day GMV per BRL of ASSUMED spend — bar = CPL varied ±50%")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, hi.max() * 1.3)
    if own:
        ax.set_title("Social stays last on GMV per BRL even if its cost per lead were 50% lower", pad=22)
        subtitle(ax, f"ASSUMED, ILLUSTRATIVE costs. Paid search beats social unless its CPL is more than "
                     f"{D['breakeven_cpl_ratio_x']} social's (assumed: {D['assumed_cpl_ratio_x']}).")
        save(fig, "12_cpl_sensitivity.png")


# ---------------------------------------------------------------- 13 landing pages
def landing_pages():
    q7 = res("07_landing_page_performance")
    q7 = q7[q7.mqls >= 100].sort_values("conversion_rate")
    fig, ax = plt.subplots(figsize=(10, 5.5))
    y = np.arange(len(q7))
    for yi, r in zip(y, q7.itertuples()):
        col = accent(r.main_channel)
        ax.plot([r.ci_low, r.ci_high], [yi, yi], color=col, lw=2, alpha=0.6)
        ax.plot(r.conversion_rate, yi, "o", ms=8, color=col, mec="white")
        ax.text(r.ci_high + 0.005, yi, f"{r.conversion_rate:.1%} · n={r.mqls} · mostly {LABEL[r.main_channel].lower()}",
                va="center", fontsize=9)
    ax.axvline(M["values"]["cohort_conversion"], color=TEXT2, ls="--", lw=1)
    ax.set_yticks(y, q7.landing_page_label)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(1, 0))
    ax.set_xlim(0, 0.42)
    ax.set_xlabel("MQL → closed-deal conversion (%) — line = 95% Wilson interval")
    ax.grid(axis="y", visible=False)
    ax.set_title(f"The main social landing page ({D['lp_social_main_label']}) converts at {D['lp_social_main_conv']}", pad=22)
    subtitle(ax, "Landing pages with ≥100 MQLs in Jan–May 2018. Colour = page's main channel. Dashed = cohort average.")
    save(fig, "13_landing_pages.png")


def reps():
    q9 = res("09_sales_team")
    q9 = q9[~q9.is_low_sample].sort_values("activation_rate_90d")
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.barh(q9.rep_label, q9.activation_rate_90d, color=GREY, height=0.6)
    for i, r in enumerate(q9.itertuples()):
        ax.text(r.activation_rate_90d + 0.005, i, f"{r.activation_rate_90d:.0%} · n={int(r.sellers_full_90d)}", va="center", fontsize=9)
    ax.axvline(M["values"]["activation_90d"], color=TEXT2, ls="--", lw=1)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(1, 0))
    ax.set_xlim(0, 0.75)
    ax.set_xlabel("Closed sellers with a first sale within 90 days (%)")
    ax.grid(axis="y", visible=False)
    ax.set_title(f"Seller activation ranges from {D['rep_act90_min']} to {D['rep_act90_max']} across sales reps", pad=22)
    subtitle(ax, "Anonymised reps with ≥10 sellers in a full 90-day window. Dashed = all reps. A coaching view: reps get different lead mixes.")
    save(fig, "14_rep_activation.png")


# ---------------------------------------------------------------- Power BI page previews
def kpi(ax, label, value, note=""):
    ax.axis("off")
    ax.add_patch(plt.Rectangle((0, 0), 1, 1, transform=ax.transAxes, color="#f5f8fc", zorder=0))
    ax.text(0.06, 0.62, value, fontsize=20, weight="bold", color=TEXT, transform=ax.transAxes)
    ax.text(0.06, 0.32, label, fontsize=10, color=TEXT2, transform=ax.transAxes)
    if note:
        ax.text(0.06, 0.1, note, fontsize=8, color=TEXT2, transform=ax.transAxes)


def page(title, n):
    fig = plt.figure(figsize=(16, 9))
    fig.suptitle(f"Power BI preview — Page {n}: {title}", x=0.02, ha="left", fontsize=16, weight="bold")
    fig.text(0.02, 0.925, "Static matplotlib mock-up of the planned report page (build it in Power BI with powerbi/BUILD_GUIDE.md)",
             fontsize=10, color=TEXT2)
    return fig


def pbi_previews():
    # Page 1
    fig = page("Executive overview", 1)
    gs = fig.add_gridspec(3, 4, height_ratios=[1, 4, 0.6], hspace=0.45, wspace=0.7, top=0.88)
    for i, (l, v) in enumerate([("MQLs (Jan–May 2018)", D["cohort_mqls"]), ("Conversion MQL → won", D["cohort_conversion"]),
                                ("Activation within 90d", D["activation_90d"]), ("Avg revenue per MQL (90d)", D["avg_rpm"])]):
        kpi(fig.add_subplot(gs[0, i]), l, v)
    ax = fig.add_subplot(gs[1, :2]); volume_vs_value(ax); ax.set_title("Lead volume vs lead value", fontsize=12)
    ax = fig.add_subplot(gs[1, 2:]); revenue_per_mql(ax); ax.set_title("Revenue per MQL (90d)", fontsize=12)
    ax.set_xlabel("BRL per MQL, 95% bootstrap interval", fontsize=9)
    t = fig.add_subplot(gs[2, :]); t.axis("off")
    t.text(0, 0.5, f"Key takeaway: social is {D['share_mqls_social']} of leads but {D['share_gmv_social']} of expected value; "
                   f"a paid-search lead is worth {D['rpm_ratio_paid_vs_social_x']} a social lead.", fontsize=12)
    save(fig, "pbi_page1_overview.png")
    # Page 2
    fig = page("Funnel", 2)
    gs = fig.add_gridspec(1, 2, top=0.86, wspace=0.3)
    ax = fig.add_subplot(gs[0, 0]); funnel(ax); ax.set_title("MQL → Won → Activated", fontsize=12)
    ax = fig.add_subplot(gs[0, 1])
    q3 = res("03_seller_activation"); q3 = q3[(q3.is_total == 0) & (q3.won_with_full_90d >= 10)].sort_values("activation_rate_90d")
    ax.barh([LABEL[c] for c in q3.channel], q3.activation_rate_90d, color=[accent(c) for c in q3.channel])
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(1, 0)); ax.set_title("Activation rate (90d) by channel", fontsize=12)
    ax.set_xlabel("% of won sellers with a first sale in 90 days")
    fig.text(0.02, 0.02, "Slicers: Channel · Business segment · First-contact month", fontsize=10, color=TEXT2)
    save(fig, "pbi_page2_funnel.png")
    # Page 3
    fig = page("Cohorts & speed", 3)
    gs = fig.add_gridspec(1, 2, top=0.86, wspace=0.35)
    ax = fig.add_subplot(gs[0, 0]); cohort_heatmap(ax); ax.set_title("Cumulative conversion by cohort", fontsize=12)
    ax = fig.add_subplot(gs[0, 1]); days_to_close(ax); ax.set_title("Days to close by channel", fontsize=12)
    save(fig, "pbi_page3_cohorts.png")
    # Page 4
    fig = page("Budget scenario (ASSUMED costs)", 4)
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 4], top=0.86, wspace=0.35, hspace=0.4)
    kpi(fig.add_subplot(gs[0, 0]), "CPL multiplier (what-if slider)", "1.00×", "range 0.50× – 1.50×")
    kpi(fig.add_subplot(gs[0, 1]), "CAC per activated seller — paid search (assumed)", D["cac_act_paid_search"])
    ax = fig.add_subplot(gs[1, 0]); sensitivity(ax); ax.set_title("GMV per BRL with CPL ±50%", fontsize=12)
    ax = fig.add_subplot(gs[1, 1])
    ue = res("scenario_unit_economics"); ue = ue[~ue.is_low_sample].sort_values("cac_per_activated_seller", ascending=False)
    ax.barh([LABEL[c] for c in ue.channel], ue.cac_per_activated_seller, color=[accent(c) for c in ue.channel])
    ax.set_xlabel("ASSUMED CAC per activated seller (BRL)"); ax.set_title("CAC per activated seller", fontsize=12)
    save(fig, "pbi_page4_budget.png")
    # Page 5
    fig = page("Seller quality", 5)
    gs = fig.add_gridspec(1, 2, top=0.86, wspace=0.45)
    ax = fig.add_subplot(gs[0, 0]); lead_type_value(ax); ax.set_title("90-day GMV per seller by lead type", fontsize=12)
    ax = fig.add_subplot(gs[0, 1]); pareto(ax); ax.set_title("Pareto of seller GMV", fontsize=12)
    fig.text(0.02, 0.02, "Drill-through: right-click a seller → Seller detail page", fontsize=10, color=TEXT2)
    save(fig, "pbi_page5_seller_quality.png")


def main():
    volume_vs_value(); revenue_per_mql(); conversion_ci(); funnel(); activation_by_channel()
    cohort_heatmap(); cohort_trend(); days_to_close(); pareto(); lead_type_value()
    scenario(); sensitivity(); landing_pages(); reps(); pbi_previews()


if __name__ == "__main__":
    main()
