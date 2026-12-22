"""Collect every headline number into results/metrics.json.

Two sections:
  "values"  — raw numbers (for code and tests)
  "display" — the same numbers formatted for prose (used by src/render_docs.py
              to fill {{placeholders}} in the write-ups, so text never drifts from data)
"""
import json

import pandas as pd

from config import RESULTS


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


def brl(x, d=0):
    return f"-R${abs(x):,.{d}f}" if x < 0 else f"R${x:,.{d}f}"


def num(x, d=0):
    return f"{x:,.{d}f}"


def main() -> dict:
    r = lambda name: pd.read_csv(RESULTS / f"{name}.csv")
    q1, q2, q3, q4, q5 = (r("01_funnel_by_channel"), r("02_speed_to_close"), r("03_seller_activation"),
                          r("04_revenue_per_lead"), r("05_volume_vs_value"))
    q6, q7, q8, q9, q10, q10b = (r("06_monthly_cohorts"), r("07_landing_page_performance"), r("08_segment_profile"),
                                 r("09_sales_team"), r("10_pareto"), r("10b_top_sellers_by_channel"))
    boot = r("bootstrap_revenue_per_mql").set_index("channel")
    ue = r("scenario_unit_economics").set_index("channel")
    stats = json.loads((RESULTS / "stats_summary.json").read_text())
    scen = json.loads((RESULTS / "scenario_summary.json").read_text())

    c1, c3, c4, c5 = (q1.set_index("channel"), q3.set_index("channel"),
                      q4.set_index("channel"), q5.set_index("channel"))
    tot1, tot3 = c1.loc["All channels"], c3.loc["All channels"]
    overall2 = q2[q2.dimension == "overall"].iloc[0]
    ch2 = q2[q2.dimension == "channel"].set_index("dimension_value")
    lt8 = q8[q8.dimension == "lead_type"].set_index("dimension_value")
    bt8 = q8[q8.dimension == "business_type"].set_index("dimension_value")
    cohort18 = q6[q6.in_analysis_cohort]
    cohort17 = q6[~q6.in_analysis_cohort & (q6.mqls >= 100)]
    lp_ok = q7
    reps_ok = q9[~q9.is_low_sample]
    realloc, realloc_dr = scen["reallocation"]["headline"], scen["reallocation"]["headline_diminishing_returns"]
    sens = scen["sensitivity"]

    social_email_mqls = c1.loc["social", "mqls"] + c1.loc["email", "mqls"]
    social_email_gmv_share = c5.loc["social", "share_of_expected_gmv_90d"] + c5.loc["email", "share_of_expected_gmv_90d"]

    v = {
        # scope
        "mqls_total_raw": int(c1.loc["All channels", "mqls_full_period"]),
        "won_total_raw": int(c1.loc["All channels", "won_full_period"]),
        "cohort_mqls": int(tot1["mqls"]),
        "cohort_won": int(tot1["won"]),
        "cohort_conversion": float(tot1["conversion_rate"]),
        "conversion_2018_min": float(cohort18["conversion_rate"].min()),
        "conversion_2018_max": float(cohort18["conversion_rate"].max()),
        "conversion_2017_max": float(cohort17["conversion_rate"].max()),
        "conversion_2017_min": float(cohort17["conversion_rate"].min()),
        "n_channels": int(len(q4)),
        # funnel by channel
        **{f"mqls_{ch}": int(c1.loc[ch, "mqls"]) for ch in q4.channel},
        **{f"conv_{ch}": float(c1.loc[ch, "conversion_rate"]) for ch in q4.channel},
        **{f"conv_ci_low_{ch}": float(c1.loc[ch, "ci_low"]) for ch in q4.channel},
        **{f"conv_ci_high_{ch}": float(c1.loc[ch, "ci_high"]) for ch in q4.channel},
        **{f"share_mqls_{ch}": float(c5.loc[ch, "share_of_mqls"]) for ch in q4.channel},
        **{f"share_gmv_{ch}": float(c5.loc[ch, "share_of_expected_gmv_90d"]) for ch in q4.channel},
        **{f"rpm_{ch}": float(c4.loc[ch, "revenue_per_mql_90d_capped"]) for ch in q4.channel},
        **{f"rpm_uncapped_{ch}": float(c4.loc[ch, "revenue_per_mql_90d"]) for ch in q4.channel},
        **{f"rpm_ci_low_{ch}": float(boot.loc[ch, "rpm_ci_low"]) for ch in q4.channel},
        **{f"rpm_ci_high_{ch}": float(boot.loc[ch, "rpm_ci_high"]) for ch in q4.channel},
        **{f"value_index_{ch}": float(c5.loc[ch, "value_index"]) for ch in q4.channel},
        **{f"act90_{ch}": float(c3.loc[ch, "activation_rate_90d"]) for ch in q4.channel},
        **{f"cac_won_{ch}": float(ue.loc[ch, "cac_per_won_seller"]) for ch in q4.channel},
        **{f"cac_act_{ch}": float(ue.loc[ch, "cac_per_activated_seller"]) for ch in q4.channel if pd.notna(ue.loc[ch, "cac_per_activated_seller"])},
        **{f"gmv_per_brl_{ch}": float(ue.loc[ch, "gmv_90d_per_brl"]) for ch in q4.channel},
        **{f"cpl_{ch}": float(ue.loc[ch, "assumed_cpl_brl"]) for ch in q4.channel},
        **{f"payback10_{ch}": float(ue.loc[ch, "payback_months_take10"]) for ch in ["paid_search", "social", "organic_search"]},
        **{f"payback20_{ch}": float(ue.loc[ch, "payback_months_take20"]) for ch in ["paid_search", "social", "organic_search"]},
        "avg_rpm": float(q5["avg_revenue_per_mql_90d"].iloc[0]),
        "gmv_cap_p99": float(q4["gmv_90d_cap_p99"].iloc[0]),
        "top_seller_share_unknown": float(c4.loc["unknown", "top_seller_share_of_gmv_90d"]),
        "rpm_ratio_paid_vs_social": float(c4.loc["paid_search", "revenue_per_mql_90d_capped"] / c4.loc["social", "revenue_per_mql_90d_capped"]),
        "social_email_mqls": int(social_email_mqls),
        "social_email_share_mqls": float(social_email_mqls / tot1["mqls"]),
        "social_email_share_gmv": float(social_email_gmv_share),
        # speed
        "median_days_to_close": float(overall2["median_days"]),
        "p75_days_to_close": float(overall2["p75_days"]),
        "share_closed_30d": float(overall2["share_closed_within_30d"]),
        "median_days_social": float(ch2.loc["social", "median_days"]),
        "median_days_paid_search": float(ch2.loc["paid_search", "median_days"]),
        "median_days_organic_search": float(ch2.loc["organic_search", "median_days"]),
        # activation
        "won_sellers_by_end": int(tot3["won_sellers"]),
        "never_sold": int(tot3["never_sold_to_date"]),
        "never_sold_share": float(1 - tot3["activation_rate_to_date"]),
        "activation_to_date": float(tot3["activation_rate_to_date"]),
        "activation_90d": float(tot3["activation_rate_90d"]),
        "won_full_90d": int(tot3["won_with_full_90d"]),
        "median_days_to_first_sale": float(tot3["median_days_to_first_sale"]),
        # segments
        "act90_online_big": float(lt8.loc["online_big", "activation_rate_90d"]),
        "gmv90_online_big": float(lt8.loc["online_big", "gmv_90d_per_seller"]),
        "act90_offline": float(lt8.loc["offline", "activation_rate_90d"]),
        "gmv90_offline": float(lt8.loc["offline", "gmv_90d_per_seller"]),
        "act90_industry": float(lt8.loc["industry", "activation_rate_90d"]),
        "gmv90_reseller": float(bt8.loc["reseller", "gmv_90d_per_seller"]),
        "gmv90_manufacturer": float(bt8.loc["manufacturer", "gmv_90d_per_seller"]),
        "act90_reseller": float(bt8.loc["reseller", "activation_rate_90d"]),
        "act90_manufacturer": float(bt8.loc["manufacturer", "activation_rate_90d"]),
        # landing pages
        "lp_count_eligible": int(len(lp_ok)),
        "lp_best_label": str(lp_ok[lp_ok.mqls >= 200].iloc[0]["landing_page_label"]),
        "lp_best_conv": float(lp_ok[lp_ok.mqls >= 200].iloc[0]["conversion_rate"]),
        "lp_social_main_label": str(lp_ok[(lp_ok.main_channel == "social")].sort_values("mqls", ascending=False).iloc[0]["landing_page_label"]),
        "lp_social_main_mqls": int(lp_ok[(lp_ok.main_channel == "social")].sort_values("mqls", ascending=False).iloc[0]["mqls"]),
        "lp_social_main_conv": float(lp_ok[(lp_ok.main_channel == "social")].sort_values("mqls", ascending=False).iloc[0]["conversion_rate"]),
        # reps
        "reps_evaluated": int(len(reps_ok)),
        "rep_act90_min": float(reps_ok["activation_rate_90d"].min()),
        "rep_act90_max": float(reps_ok["activation_rate_90d"].max()),
        # pareto
        "top10_gmv_share": float(q10.loc[q10.decile == 1, "cumulative_share_of_gmv"].iloc[0]),
        "top20_gmv_share": float(q10.loc[q10.decile == 2, "cumulative_share_of_gmv"].iloc[0]),
        "sellers_in_pareto": int(q10["sellers"].sum()),
        # stats
        "chi2": stats["chi_square"]["chi2"],
        "chi2_dof": stats["chi_square"]["dof"],
        "chi2_p": stats["chi_square"]["p_value"],
        "wilson_all_match": stats["wilson_all_match"],
        "prob_paid_beats_social": stats["prob_beats"]["paid_search_vs_social"],
        "prob_paid_beats_email": stats["prob_beats"]["paid_search_vs_email"],
        "prob_paid_beats_organic": stats["prob_beats"]["paid_search_vs_organic_search"],
        # scenario
        "breakeven_cpl_ratio": sens["breakeven_cpl_ratio_paid_vs_social"],
        "assumed_cpl_ratio": sens["assumed_cpl_ratio_paid_vs_social"],
        "joint_paid_beats_social": sens["joint_paid_search_beats_social_share"],
        "joint_social_bottom": sens["joint_social_bottom_share"],
        "oat_paid_beats_social_all": sens["oat_paid_search_beats_social_all"],
        "realloc_from": realloc["from_channel"],
        "realloc_to": realloc["to_channel"],
        "realloc_share": realloc["budget_shift_share"],
        "realloc_budget": realloc["budget_moved_per_quarter_brl"],
        "realloc_mqls_lost": realloc["mqls_lost"],
        "realloc_mqls_gained": realloc["mqls_gained"],
        "realloc_act": realloc["delta_activated_sellers"],
        "realloc_act_low": realloc["delta_activated_low"],
        "realloc_act_high": realloc["delta_activated_high"],
        "realloc_gmv": realloc["delta_gmv_90d_brl"],
        "realloc_gmv_low": realloc["delta_gmv_low"],
        "realloc_gmv_high": realloc["delta_gmv_high"],
        "realloc_dr_gmv": realloc_dr["delta_gmv_90d_brl"],
        "realloc_dr_gmv_low": realloc_dr["delta_gmv_low"],
        "realloc_dr_gmv_high": realloc_dr["delta_gmv_high"],
        "realloc_dr_act": realloc_dr["delta_activated_sellers"],
        "social_quarter_budget": float(ue.loc["social", "assumed_spend_per_quarter_brl"]),
    }

    # ---- display strings -------------------------------------------------
    d = {}
    for k, x in v.items():
        if isinstance(x, str):
            d[k] = x
        elif isinstance(x, bool):
            d[k] = "yes" if x else "no"
        elif k.startswith(("conv", "share", "act90", "activation", "never_sold_share", "top10", "top20",
                           "social_email_share", "prob_", "joint_", "rep_act90", "lp_best_conv",
                           "lp_social_main_conv", "conversion", "cohort_conversion", "top_seller_share")):
            d[k] = pct(x)
        elif k == "rpm_ratio_paid_vs_social":
            d[k] = f"{x:.2f}"
        elif k.startswith(("rpm", "avg_rpm", "gmv90", "gmv_cap", "cac", "cpl", "realloc_gmv", "realloc_dr_gmv",
                           "realloc_budget", "social_quarter_budget")):
            d[k] = brl(x, 2) if k.startswith(("rpm", "avg_rpm")) else brl(x)
        elif k.startswith(("value_index", "gmv_per_brl", "rpm_ratio", "breakeven", "assumed_cpl_ratio")):
            d[k] = f"{x:.2f}"
        elif k.startswith(("payback", "median_days", "p75")):
            d[k] = num(x, 1) if x != int(x) else num(x)
        elif k == "chi2_p":
            d[k] = "< 0.001" if x < 0.001 else f"{x:.3f}"
        elif k in ("realloc_act", "realloc_act_low", "realloc_act_high", "realloc_dr_act", "chi2"):
            d[k] = num(x, 1)
        elif k == "realloc_share":
            d[k] = pct(x, 0)
        else:
            d[k] = num(x)
    # a few derived phrases
    d["rpm_ratio_paid_vs_social_x"] = f"{v['rpm_ratio_paid_vs_social']:.1f}×"
    d["breakeven_cpl_ratio_x"] = f"{v['breakeven_cpl_ratio']:.1f}×"
    d["assumed_cpl_ratio_x"] = f"{v['assumed_cpl_ratio']:.1f}×"
    d["never_sold_share_round"] = pct(v["never_sold_share"], 0)
    d["top10_gmv_share_round"] = pct(v["top10_gmv_share"], 0)
    d["share_mqls_social_round"] = pct(v["share_mqls_social"], 0)
    d["share_gmv_social_round"] = pct(v["share_gmv_social"], 0)

    out = {"_note": "Generated by src/build_metrics.py from results/*.csv. Do not edit by hand.",
           "values": v, "display": d}
    (RESULTS / "metrics.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"metrics.json: {len(v)} values")
    return out


if __name__ == "__main__":
    main()
