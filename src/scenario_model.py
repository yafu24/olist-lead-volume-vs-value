"""Budget scenario model — turns the channel analysis into a budget decision.

THE COST DATA IS ASSUMED AND ILLUSTRATIVE (results/assumptions.csv). The Olist
dataset has no ad spend. A real team would replace `assumed_cpl_brl` with actual
spend ÷ MQLs per channel from the ad platforms / finance, and re-run this script.

Outputs
  results/scenario_unit_economics.csv   CAC, CAC per activated seller, GMV per BRL, payback
  results/scenario_sensitivity.csv      CPL ±50% one-at-a-time: does the ranking change?
  results/scenario_reallocation.csv     shift X% of budget from worst to best scalable channel
"""
import json

import duckdb
import numpy as np
import pandas as pd

from config import RESULTS, WAREHOUSE

TAKE_RATES = (0.10, 0.20)      # ASSUMED marketplace commission range
COHORT_MONTHS = 5              # analysis cohort = Jan–May 2018
QUARTER_FACTOR = 3 / COHORT_MONTHS
SHIFT_SHARES = (0.10, 0.20, 0.30, 0.50)
HEADLINE_SHIFT = 0.20
N_BOOT = 2000
SEED = 7


def channel_table() -> pd.DataFrame:
    q4 = pd.read_csv(RESULTS / "04_revenue_per_lead.csv")
    q3 = pd.read_csv(RESULTS / "03_seller_activation.csv")
    a = pd.read_csv(RESULTS / "assumptions.csv")
    df = (q4[["channel", "mqls", "won", "conversion_rate", "sellers_full_90d",
              "gmv_90d_per_won_seller_capped", "revenue_per_mql_90d_capped", "is_low_sample"]]
          .merge(q3[["channel", "activated_90d", "won_with_full_90d"]], on="channel")
          .merge(a[["channel", "assumed_cpl_brl", "scalable_with_budget"]], on="channel"))
    # recompute rates from counts (the CSV rates are rounded to 4 dp)
    df["conversion_rate"] = df["won"] / df["mqls"]
    df["activation_rate_90d"] = df["activated_90d"] / df["won_with_full_90d"]
    return df.drop(columns=["activated_90d", "won_with_full_90d"])


def unit_economics(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d["assumed_spend_cohort_brl"] = d["mqls"] * d["assumed_cpl_brl"]
    d["assumed_spend_per_quarter_brl"] = d["assumed_spend_cohort_brl"] * QUARTER_FACTOR
    d["cac_per_won_seller"] = d["assumed_cpl_brl"] / d["conversion_rate"]
    d["cac_per_activated_seller"] = d["cac_per_won_seller"] / d["activation_rate_90d"]
    d["gmv_90d_per_brl"] = d["revenue_per_mql_90d_capped"] / d["assumed_cpl_brl"]
    monthly_gmv = d["gmv_90d_per_won_seller_capped"] / 3       # assumes the 90-day pace continues
    for tr in TAKE_RATES:
        d[f"payback_months_take{int(tr*100)}"] = d["cac_per_won_seller"] / (monthly_gmv * tr)
    d = d.replace([np.inf, -np.inf], np.nan).round(2)
    d["rank_gmv_per_brl"] = d["gmv_90d_per_brl"].where(~d["is_low_sample"]).rank(ascending=False)
    d.insert(1, "cost_basis", "ASSUMED CPL - ILLUSTRATIVE")
    return d.sort_values("gmv_90d_per_brl", ascending=False)


def ranking(df: pd.DataFrame, cpl: pd.Series) -> list:
    """Channels (excluding low-sample) ordered best -> worst by GMV per BRL."""
    ok = df[~df["is_low_sample"]].set_index("channel")
    return list((ok["revenue_per_mql_90d_capped"] / cpl[ok.index]).sort_values(ascending=False).index)


def sensitivity(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    base_cpl = df.set_index("channel")["assumed_cpl_brl"].astype(float)
    base = ranking(df, base_cpl)
    rows = []
    for ch in base:
        for mult in (0.5, 1.5):
            cpl = base_cpl.copy(); cpl[ch] *= mult
            r = ranking(df, cpl)
            rows.append({"channel_changed": ch, "cpl_multiplier": mult,
                         "new_ranking": " > ".join(r),
                         "top_channel": r[0], "bottom_channel": r[-1],
                         "top_unchanged": r[0] == base[0], "bottom_unchanged": r[-1] == base[-1],
                         "paid_search_beats_social": r.index("paid_search") < r.index("social")})
    out = pd.DataFrame(rows)
    out.to_csv(RESULTS / "scenario_sensitivity.csv", index=False)
    # joint test: every CPL varies at once, uniformly in [0.5x, 1.5x]
    rng = np.random.default_rng(SEED)
    ok = df[~df["is_low_sample"]].set_index("channel")
    rpm = ok["revenue_per_mql_90d_capped"]
    draws = rng.uniform(0.5, 1.5, size=(5000, len(ok))) * base_cpl[ok.index].to_numpy()
    per_brl = rpm.to_numpy() / draws
    cols = list(ok.index)
    ps, so = cols.index("paid_search"), cols.index("social")
    rpm_ps, rpm_so = rpm["paid_search"], rpm["social"]
    summary = {
        "base_ranking": base,
        "oat_paid_search_beats_social_all": bool(out["paid_search_beats_social"].all()),
        "oat_bottom_unchanged_share": round(float(out["bottom_unchanged"].mean()), 3),
        "oat_top_unchanged_share": round(float(out["top_unchanged"].mean()), 3),
        "joint_paid_search_beats_social_share": round(float((per_brl[:, ps] > per_brl[:, so]).mean()), 4),
        "joint_social_bottom_share": round(float((per_brl.argmin(axis=1) == so).mean()), 4),
        "breakeven_cpl_ratio_paid_vs_social": round(float(rpm_ps / rpm_so), 2),
        "assumed_cpl_ratio_paid_vs_social": round(float(base_cpl["paid_search"] / base_cpl["social"]), 2),
    }
    return out, summary


def load_leads() -> pd.DataFrame:
    con = duckdb.connect(str(WAREHOUSE), read_only=True)
    df = con.sql("""select channel, is_won, coalesce(has_full_90d_window,false) full90,
                           is_activated_90d, gmv_90d
                    from fct_leads where in_analysis_cohort
                    order by mql_id""").df()   # fixed order -> reproducible bootstrap
    con.close()
    return df


def lead_rates(won, full90, act, gmv):
    """Per-MQL rates: activated sellers per MQL and capped 90-day GMV per MQL."""
    conv = won.mean()
    m = won & full90
    return conv * act[m].mean(), conv * gmv[m].mean()


def reallocation(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    ue = unit_economics(df).set_index("channel")
    cand = ue[(ue["scalable_with_budget"]) & (~ue["is_low_sample"])]
    src = cand["gmv_90d_per_brl"].idxmin()     # lowest value per BRL among buyable channels
    dst = cand["gmv_90d_per_brl"].idxmax()     # highest value per BRL among buyable channels
    cap = float(pd.read_csv(RESULTS / "04_revenue_per_lead.csv")["gmv_90d_cap_p99"].iloc[0])
    leads = load_leads()
    arr = {}
    for ch in (src, dst):
        g = leads[leads.channel == ch]
        arr[ch] = (g["is_won"].to_numpy(bool), g["full90"].to_numpy(bool),
                   g["is_activated_90d"].to_numpy(bool), np.minimum(g["gmv_90d"].to_numpy(float), cap))
    rng = np.random.default_rng(SEED)
    boot = {ch: [] for ch in (src, dst)}
    for _ in range(N_BOOT):
        for ch in (src, dst):
            n = len(arr[ch][0]); idx = rng.integers(0, n, n)
            boot[ch].append(lead_rates(*(x[idx] for x in arr[ch])))
    boot = {ch: np.array(v) for ch, v in boot.items()}   # columns: act/MQL, GMV/MQL
    point = {ch: np.array(lead_rates(*arr[ch])) for ch in (src, dst)}

    q_budget_src = ue.loc[src, "assumed_spend_per_quarter_brl"]
    rows = []
    for share in SHIFT_SHARES:
        for eff in (1.0, 0.5):            # 0.5 = marginal leads only half as good (diminishing returns)
            moved = q_budget_src * share
            lost_mqls = moved / ue.loc[src, "assumed_cpl_brl"]
            new_mqls = moved / ue.loc[dst, "assumed_cpl_brl"]
            def delta(rates_src, rates_dst):
                return new_mqls * eff * rates_dst - lost_mqls * rates_src
            d_point = delta(point[src], point[dst])
            d_boot = delta(boot[src], boot[dst])
            rows.append({
                "from_channel": src, "to_channel": dst, "budget_shift_share": share,
                "marginal_efficiency": eff, "budget_moved_per_quarter_brl": round(moved, 0),
                "mqls_lost": round(lost_mqls, 0), "mqls_gained": round(new_mqls, 0),
                "delta_activated_sellers": round(d_point[0], 1),
                "delta_activated_low": round(np.percentile(d_boot[:, 0], 2.5), 1),
                "delta_activated_high": round(np.percentile(d_boot[:, 0], 97.5), 1),
                "delta_gmv_90d_brl": round(d_point[1], 0),
                "delta_gmv_low": round(np.percentile(d_boot[:, 1], 2.5), 0),
                "delta_gmv_high": round(np.percentile(d_boot[:, 1], 97.5), 0),
                "cost_basis": "ASSUMED CPL - ILLUSTRATIVE",
            })
    out = pd.DataFrame(rows)
    out.to_csv(RESULTS / "scenario_reallocation.csv", index=False)
    head = out[(out.budget_shift_share == HEADLINE_SHIFT) & (out.marginal_efficiency == 1.0)].iloc[0].to_dict()
    head_dr = out[(out.budget_shift_share == HEADLINE_SHIFT) & (out.marginal_efficiency == 0.5)].iloc[0].to_dict()
    return out, {"headline": head, "headline_diminishing_returns": head_dr}


def main() -> dict:
    df = channel_table()
    ue = unit_economics(df)
    ue.to_csv(RESULTS / "scenario_unit_economics.csv", index=False)
    _, sens = sensitivity(df)
    _, realloc = reallocation(df)
    print(ue.to_string()); print(sens); print(realloc)
    return {"sensitivity": sens, "reallocation": realloc}


def default(o):
    """Make numpy types JSON-serialisable."""
    return o.item() if hasattr(o, "item") else str(o)


if __name__ == "__main__":
    summary = main()
    (RESULTS / "scenario_summary.json").write_text(json.dumps(summary, indent=2, default=default))
