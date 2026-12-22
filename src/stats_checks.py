"""Statistical checks behind the headline numbers.

1. Wilson 95% CIs: recompute in Python (statsmodels) and compare with the SQL version.
2. Chi-square test: is conversion rate independent of channel? (large channels only)
3. Bootstrap (2,000 resamples) 95% CIs for revenue per MQL (90-day, P99-capped GMV).
Outputs: results/stats_wilson_check.csv, results/stats_chi_square.csv,
         results/bootstrap_revenue_per_mql.csv
"""
import json

import duckdb
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency
from statsmodels.stats.proportion import proportion_confint

from config import RESULTS, WAREHOUSE

N_BOOT = 2000
SEED = 42


def load_cohort_leads() -> pd.DataFrame:
    con = duckdb.connect(str(WAREHOUSE), read_only=True)
    df = con.sql("""
        select channel, is_won, coalesce(has_full_90d_window, false) as full90,
               is_activated_90d, gmv_90d
        from fct_leads where in_analysis_cohort
        order by mql_id""").df()   # fixed order -> reproducible bootstrap
    con.close()
    return df


def gmv_cap() -> float:
    """The P99 cap used by the SQL (read from the Q4 result so both always agree)."""
    return float(pd.read_csv(RESULTS / "04_revenue_per_lead.csv")["gmv_90d_cap_p99"].iloc[0])


def wilson_check() -> pd.DataFrame:
    q1 = pd.read_csv(RESULTS / "01_funnel_by_channel.csv")
    lo, hi = proportion_confint(q1["won"], q1["mqls"], alpha=0.05, method="wilson")
    q1["py_ci_low"], q1["py_ci_high"] = lo.round(4), hi.round(4)
    q1["matches_sql"] = (abs(q1["py_ci_low"] - q1["ci_low"]) < 1e-3) & (abs(q1["py_ci_high"] - q1["ci_high"]) < 1e-3)
    out = q1[["channel", "mqls", "won", "ci_low", "py_ci_low", "ci_high", "py_ci_high", "matches_sql"]]
    out.to_csv(RESULTS / "stats_wilson_check.csv", index=False)
    return out


def chi_square(df: pd.DataFrame) -> dict:
    """Chi-square test of independence: channel x (won / not won), channels with >=100 MQLs."""
    big = df.groupby("channel").filter(lambda g: len(g) >= 100)
    table = pd.crosstab(big["channel"], big["is_won"])
    chi2, p, dof, expected = chi2_contingency(table)
    res = {"chi2": round(float(chi2), 2), "dof": int(dof), "p_value": float(p),
           "channels_tested": int(table.shape[0]), "min_expected_count": round(float(expected.min()), 1)}
    pd.DataFrame([res]).to_csv(RESULTS / "stats_chi_square.csv", index=False)
    return res


def revenue_per_mql(won: np.ndarray, full90: np.ndarray, gmv_capped: np.ndarray) -> float:
    """conversion rate x mean capped 90-day GMV of full-window won sellers (same as SQL Q4)."""
    conv = won.mean()
    mask = won & full90
    return conv * gmv_capped[mask].mean() if mask.any() else np.nan


def bootstrap(df: pd.DataFrame, cap: float) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    rows = []
    for ch, g in df.groupby("channel", sort=True):
        won = g["is_won"].to_numpy(bool)
        full90 = g["full90"].to_numpy(bool)
        act = g["is_activated_90d"].to_numpy(bool)
        gmv = np.minimum(g["gmv_90d"].to_numpy(float), cap)
        n = len(g)
        point = revenue_per_mql(won, full90, gmv)
        boots, convs, acts = [], [], []
        for _ in range(N_BOOT):
            idx = rng.integers(0, n, n)          # resample leads with replacement
            w, f, a, v = won[idx], full90[idx], act[idx], gmv[idx]
            boots.append(revenue_per_mql(w, f, v))
            convs.append(w.mean())
            m = w & f
            acts.append(a[m].mean() if m.any() else np.nan)
        boots = np.array(boots)
        rows.append({
            "channel": ch, "mqls": n,
            "revenue_per_mql_90d_capped": round(point, 2),
            "rpm_ci_low": round(np.nanpercentile(boots, 2.5), 2),
            "rpm_ci_high": round(np.nanpercentile(boots, 97.5), 2),
            "conv_ci_low": round(np.nanpercentile(convs, 2.5), 4),
            "conv_ci_high": round(np.nanpercentile(convs, 97.5), 4),
            "act90_ci_low": round(np.nanpercentile(acts, 2.5), 4),
            "act90_ci_high": round(np.nanpercentile(acts, 97.5), 4),
        })
    out = pd.DataFrame(rows).sort_values("revenue_per_mql_90d_capped", ascending=False)
    out.to_csv(RESULTS / "bootstrap_revenue_per_mql.csv", index=False)
    return out


def prob_a_beats_b(df: pd.DataFrame, cap: float, a: str, b: str) -> float:
    """Share of paired bootstrap resamples in which channel a has higher revenue per MQL than b."""
    rng = np.random.default_rng(SEED)
    ga, gb = df[df.channel == a], df[df.channel == b]
    def arrays(g):
        return (g["is_won"].to_numpy(bool), g["full90"].to_numpy(bool),
                np.minimum(g["gmv_90d"].to_numpy(float), cap))
    A, B = arrays(ga), arrays(gb)
    wins = 0
    for _ in range(N_BOOT):
        ia = rng.integers(0, len(ga), len(ga)); ib = rng.integers(0, len(gb), len(gb))
        ra = revenue_per_mql(*(x[ia] for x in A)); rb = revenue_per_mql(*(x[ib] for x in B))
        wins += ra > rb
    return wins / N_BOOT


def main() -> dict:
    df = load_cohort_leads()
    cap = gmv_cap()
    w = wilson_check()
    chi = chi_square(df)
    boot = bootstrap(df, cap)
    probs = {
        "paid_search_vs_social": prob_a_beats_b(df, cap, "paid_search", "social"),
        "paid_search_vs_email": prob_a_beats_b(df, cap, "paid_search", "email"),
        "paid_search_vs_organic_search": prob_a_beats_b(df, cap, "paid_search", "organic_search"),
    }
    print(w.to_string()); print(chi); print(boot.to_string()); print(probs)
    return {"wilson_all_match": bool(w["matches_sql"].all()), "chi_square": chi, "prob_beats": probs}


def default(o):
    """Make numpy types JSON-serialisable."""
    return o.item() if hasattr(o, "item") else str(o)


if __name__ == "__main__":
    summary = main()
    (RESULTS / "stats_summary.json").write_text(json.dumps(summary, indent=2, default=default))
