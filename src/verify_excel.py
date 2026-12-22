"""Verify the Excel workbook: it opens, and its formulas give the SQL numbers.

Excel is not needed: the open-source `formulas` package evaluates the workbook's
formulas in Python. We compare key outputs with results/*.csv (from SQL) and
write results/excel_check.csv. Also tests that changing an input (take rate)
changes the outputs.
"""
import shutil
import tempfile
from pathlib import Path

import formulas
import openpyxl
import pandas as pd

from config import EXCEL, RESULTS

WB = EXCEL / "Olist_Channel_Analysis.xlsx"


def evaluate(path: Path) -> dict:
    sol = formulas.ExcelModel().loads(str(path)).finish().calculate()
    out = {}
    for k, v in sol.items():
        if "!" in k and ":" not in k.split("!")[1]:
            sheet = k.split("]")[1].split("'")[0]
            val = v.value[0][0] if hasattr(v, "value") else v
            out[(sheet.upper(), k.split("!")[1].upper())] = val
    return out


def main() -> pd.DataFrame:
    wb = openpyxl.load_workbook(WB)          # 1) the file opens
    assert {"README", "Leads_Data", "Channel_Summary", "Scenario_Model", "Cohort"} <= set(wb.sheetnames)
    ws = wb["Channel_Summary"]
    rows = {ws.cell(row=r, column=1).value: r for r in range(6, 17)}
    vals = evaluate(WB)
    get = lambda sheet, cell: float(vals[(sheet.upper(), cell)])

    q1 = pd.read_csv(RESULTS / "01_funnel_by_channel.csv").set_index("channel")
    q3 = pd.read_csv(RESULTS / "03_seller_activation.csv").set_index("channel")
    q4 = pd.read_csv(RESULTS / "04_revenue_per_lead.csv").set_index("channel")
    q5 = pd.read_csv(RESULTS / "05_volume_vs_value.csv")
    q6 = pd.read_csv(RESULTS / "06_monthly_cohorts.csv").set_index("cohort_month")
    ue = pd.read_csv(RESULTS / "scenario_unit_economics.csv").set_index("channel")
    checks = []

    def check(what, excel, sql, tol):
        # absolute tolerance, or 0.05% relative for values built from 2-dp rounded inputs
        ok = abs(excel - float(sql)) <= max(tol, 0.0005 * abs(float(sql)))
        checks.append({"check": what, "excel": round(excel, 4), "sql_or_python": round(float(sql), 4), "match": ok})

    for ch, r in rows.items():
        if ch == "All channels":
            check("Total MQLs", get("Channel_Summary", f"B{r}"), q1.loc[ch, "mqls"], 0)
            check("Total conversion", get("Channel_Summary", f"D{r}"), q1.loc[ch, "conversion_rate"], 1e-4)
            check("Avg revenue per MQL", get("Channel_Summary", f"J{r}"), q5["avg_revenue_per_mql_90d"].iloc[0], 0.01)
            continue
        check(f"{ch} MQLs", get("Channel_Summary", f"B{r}"), q1.loc[ch, "mqls"], 0)
        check(f"{ch} won", get("Channel_Summary", f"C{r}"), q1.loc[ch, "won"], 0)
        check(f"{ch} conversion", get("Channel_Summary", f"D{r}"), q1.loc[ch, "conversion_rate"], 1e-4)
        check(f"{ch} activation 90d", get("Channel_Summary", f"G{r}"), q3.loc[ch, "activation_rate_90d"], 1e-4)
        check(f"{ch} revenue per MQL (capped)", get("Channel_Summary", f"J{r}"), q4.loc[ch, "revenue_per_mql_90d_capped"], 0.01)
    sc = openpyxl.load_workbook(WB)["Scenario_Model"]
    for r in range(8, 18):
        ch = sc[f"A{r}"].value
        check(f"{ch} CAC per won seller", get("Scenario_Model", f"G{r}"), ue.loc[ch, "cac_per_won_seller"], 0.01)
        if pd.notna(ue.loc[ch, "payback_months_take10"]):
            check(f"{ch} payback @10%", get("Scenario_Model", f"J{r}"), ue.loc[ch, "payback_months_take10"], 0.01)
    coh = openpyxl.load_workbook(WB)["Cohort"]
    for r in range(6, 18):
        m = coh[f"A{r}"].value
        check(f"cohort {m} won within 90d", get("Cohort", f"G{r}"), q6.loc[m, "won_within_90d_rate"], 1e-4)

    # 3) inputs drive outputs: set take rate to 20% and payback should halve
    tmp = Path(tempfile.mkdtemp()) / "check.xlsx"
    shutil.copy(WB, tmp)
    wb2 = openpyxl.load_workbook(tmp)
    wb2["Scenario_Model"]["B3"] = 0.20
    wb2.save(tmp)
    vals2 = evaluate(tmp)
    r_ps = next(r for r in range(8, 18) if sc[f"A{r}"].value == "paid_search")
    check("paid_search payback @20% (input changed)", float(vals2[("SCENARIO_MODEL", f"J{r_ps}")]),
          ue.loc["paid_search", "payback_months_take20"], 0.01)

    out = pd.DataFrame(checks)
    out.to_csv(RESULTS / "excel_check.csv", index=False)
    print(f"{out['match'].sum()} / {len(out)} Excel checks match")
    if not out["match"].all():
        print(out[~out["match"]].to_string())
    return out


if __name__ == "__main__":
    main()
