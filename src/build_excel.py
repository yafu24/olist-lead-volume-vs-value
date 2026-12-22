"""Build excel/Olist_Channel_Analysis.xlsx with openpyxl.

Every number on the summary sheets is a LIVE FORMULA over the Leads_Data sheet
(COUNTIFS / SUMIFS / AVERAGEIFS / INDEX-MATCH / SUMPRODUCT / RANK), so the
workbook can be audited and the scenario inputs drive the outputs.
Readable named ranges (LD_channel, LD_is_won, ...) point at Leads_Data columns.
"""
import duckdb
from openpyxl import Workbook
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

import pandas as pd

from config import EXCEL, RESULTS, WAREHOUSE

OUT = EXCEL / "Olist_Channel_Analysis.xlsx"
HEADER = PatternFill("solid", fgColor="1F4E79")
INPUT = PatternFill("solid", fgColor="FFF2CC")       # yellow = input cell
TOTAL = PatternFill("solid", fgColor="EDEDED")
WARN = PatternFill("solid", fgColor="FCE4D6")
WHITE_BOLD = Font(color="FFFFFF", bold=True)
BOLD = Font(bold=True)
TITLE = Font(bold=True, size=14)
THIN = Border(bottom=Side(style="thin", color="BFBFBF"))
PCT, BRL, BRL2, NUM, DEC = "0.0%", '"R$"#,##0', '"R$"#,##0.00', "#,##0", "0.00"

LEADS_SQL = """
select
    f.mql_id,
    f.first_contact_date,
    strftime(f.contact_month, '%Y-%m')                         as contact_month,
    f.channel,
    lp.landing_page_label,
    case when f.in_analysis_cohort then 1 else 0 end           as in_cohort,
    case when f.is_won then 1 else 0 end                       as is_won,
    f.won_date,
    f.days_to_close,
    coalesce(f.lead_type, '')                                  as lead_type,
    coalesce(f.business_segment, '')                           as business_segment,
    coalesce(r.rep_label, '')                                  as sales_rep,
    case when f.has_full_90d_window then 1 else 0 end          as has_full_90d,
    case when f.is_activated_90d then 1 else 0 end             as is_activated_90d,
    round(f.gmv_90d, 2)                                        as gmv_90d,
    round(f.gmv_total, 2)                                      as gmv_total,
    case when f.flag_won_before_contact then 1 else 0 end      as flag_bad_date
from fct_leads f
join dim_landing_page lp on lp.landing_page_id = f.landing_page_id
left join dim_sales_rep r on r.rep_id = f.sr_id
order by f.first_contact_date, f.mql_id
"""
# Leads_Data column -> named range
NAMES = {"contact_month": "LD_month", "channel": "LD_channel", "in_cohort": "LD_in_cohort",
         "is_won": "LD_is_won", "days_to_close": "LD_days", "has_full_90d": "LD_full90",
         "is_activated_90d": "LD_act90", "gmv_90d": "LD_gmv90", "flag_bad_date": "LD_bad_date",
         "gmv_90d_capped": "LD_gmv90_capped"}


def style_header(ws, row, ncols, start_col=1):
    for c in range(start_col, start_col + ncols):
        cell = ws.cell(row=row, column=c)
        cell.fill, cell.font = HEADER, WHITE_BOLD
        cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")


def widths(ws, w):
    for i, width in enumerate(w, 1):
        ws.column_dimensions[get_column_letter(i)].width = width


def build_readme(wb):
    ws = wb.active
    ws.title = "README"
    rows = [
        ("Olist — Lead volume vs lead value by marketing channel", TITLE),
        ("Every number on the summary tabs is a live formula over Leads_Data. Yellow cells are inputs.", None),
        ("", None),
        ("Tab", BOLD),
        ("Leads_Data — one row per MQL (fct_leads from the SQL model), formatted as an Excel Table with filters. "
         "gmv_90d_capped is a formula column (MIN of 90-day GMV and the P99 cap).", None),
        ("Channel_Summary — funnel and value by channel: COUNTIFS, SUMIFS, AVERAGEIFS, IFERROR, INDEX/MATCH, "
         "SUMPRODUCT, RANK. Colour scale on revenue per MQL.", None),
        ("Scenario_Model — ASSUMED, ILLUSTRATIVE cost per lead and take rate (yellow inputs) → CAC, CAC per "
         "activated seller, GMV per R$, payback, commission ROI. Change an input and everything recalculates.", None),
        ("Cohort — monthly first-contact cohorts: cumulative conversion within 30/60/90/180 days (heat map).", None),
        ("", None),
        ("Definitions", BOLD),
        ("Analysis cohort = MQLs first contacted Jan–May 2018 (closed-deal tracking starts Dec 2017).", None),
        ("Revenue per MQL (90d) = conversion rate × average capped 90-day GMV per won seller with a full 90-day window.", None),
        ("Activation (90d) = won seller made ≥1 sale within 90 days of closing (sellers won by 3 Jun 2018).", None),
        ("Costs on Scenario_Model are ASSUMPTIONS — the dataset has no ad spend. Replace with real spend per channel.", None),
        ("Source: Olist Marketing Funnel + Brazilian E-Commerce public datasets (Kaggle). Currency: BRL (R$).", None),
    ]
    for i, (text, font) in enumerate(rows, 1):
        c = ws.cell(row=i, column=1, value=text)
        if font:
            c.font = font
    ws.column_dimensions["A"].width = 130


def build_leads(wb, df, cap):
    ws = wb.create_sheet("Leads_Data")
    cols = list(df.columns) + ["gmv_90d_capped"]
    ws.append(cols)
    n = len(df)
    gcol = get_column_letter(cols.index("gmv_90d") + 1)
    fcol = get_column_letter(cols.index("has_full_90d") + 1)
    for i, row in enumerate(df.itertuples(index=False), start=2):
        vals = [None if pd.isna(v) else (v.to_pydatetime() if hasattr(v, "to_pydatetime") else v) for v in row]
        # calculated column: cap each seller's 90-day GMV at P99 (only for full-window sellers)
        vals.append(f"=IF({fcol}{i}=1,MIN({gcol}{i},Channel_Summary!$C$3),0)")
        ws.append(vals)
    last = n + 1
    ref = f"A1:{get_column_letter(len(cols))}{last}"
    t = Table(displayName="tblLeads", ref=ref)
    t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    ws.add_table(t)
    ws.freeze_panes = "A2"
    for name_col, range_name in NAMES.items():
        col = get_column_letter(cols.index(name_col) + 1)
        wb.defined_names[range_name] = DefinedName(range_name, attr_text=f"Leads_Data!${col}$2:${col}${last}")
    for col_name in ("first_contact_date", "won_date"):
        L = get_column_letter(cols.index(col_name) + 1)
        for r in range(2, last + 1):
            ws[f"{L}{r}"].number_format = "yyyy-mm-dd"
    widths(ws, [34, 14, 10, 18, 10, 9, 7, 12, 9, 16, 22, 10, 10, 10, 11, 11, 9, 12])
    return cols


def build_channel_summary(wb, channels, cap):
    ws = wb.create_sheet("Channel_Summary", 1)
    ws["A1"] = "Channel summary — Jan–May 2018 MQL cohort (all values are formulas over Leads_Data)"
    ws["A1"].font = TITLE
    ws["A3"] = "P99 cap on a seller's 90-day GMV (from SQL Q4, R$):"
    ws["C3"] = cap
    ws["C3"].number_format = BRL2
    ws["D3"] = "Caps one-off mega sellers so a single deal cannot drive the channel ranking."
    heads = ["Channel", "MQLs", "Won deals", "Conversion", "Won sellers (full 90d window)", "Activated in 90d",
             "Activation rate (90d)", "Capped 90d GMV (R$)", "90d GMV per won seller (R$)", "Revenue per MQL 90d (R$)",
             "Avg days to close", "Value index (1 = avg)", "Rank by value", "Assumed CPL (R$) — from Scenario_Model"]
    ws.append([])
    ws.append(heads)
    style_header(ws, 5, len(heads))
    first = 6
    total = first + len(channels)
    for i, ch in enumerate(channels):
        r = first + i
        coh = f'LD_channel,$A{r},LD_in_cohort,1'
        ws.append([
            ch,
            f"=COUNTIFS({coh})",
            f"=COUNTIFS({coh},LD_is_won,1)",
            f"=IFERROR(C{r}/B{r},0)",
            f"=COUNTIFS({coh},LD_full90,1)",
            f"=COUNTIFS({coh},LD_full90,1,LD_act90,1)",
            f"=IFERROR(F{r}/E{r},0)",
            f"=SUMIFS(LD_gmv90_capped,{coh})",
            f"=IFERROR(H{r}/E{r},0)",
            f"=D{r}*I{r}",
            f'=IFERROR(AVERAGEIFS(LD_days,{coh},LD_is_won,1,LD_bad_date,0),"")',
            f"=IFERROR(J{r}/$J${total},0)",
            f"=RANK(J{r},$J${first}:$J${total - 1})",
            f"=IFERROR(INDEX(Scenario_Model!$B$8:$B$17,MATCH($A{r},Scenario_Model!$A$8:$A$17,0)),\"\")",
        ])
    lr = total - 1
    ws.append(["All channels", f"=SUM(B{first}:B{lr})", f"=SUM(C{first}:C{lr})", f"=IFERROR(C{total}/B{total},0)",
               f"=SUM(E{first}:E{lr})", f"=SUM(F{first}:F{lr})", f"=IFERROR(F{total}/E{total},0)",
               f"=SUM(H{first}:H{lr})", f"=IFERROR(H{total}/E{total},0)",
               f"=SUMPRODUCT(B{first}:B{lr},J{first}:J{lr})/B{total}",
               f'=IFERROR(AVERAGEIFS(LD_days,LD_in_cohort,1,LD_is_won,1,LD_bad_date,0),"")', 1, "", ""])
    for c in range(1, len(heads) + 1):
        ws.cell(row=total, column=c).fill = TOTAL
        ws.cell(row=total, column=c).font = BOLD
    fmt = {2: NUM, 3: NUM, 4: PCT, 5: NUM, 6: NUM, 7: PCT, 8: BRL, 9: BRL, 10: BRL2, 11: "0.0", 12: DEC, 13: "0", 14: BRL}
    for r in range(first, total + 1):
        for c, f in fmt.items():
            ws.cell(row=r, column=c).number_format = f
    ws.conditional_formatting.add(f"J{first}:J{lr}", ColorScaleRule(start_type="min", start_color="F8696B",
                                  mid_type="percentile", mid_value=50, mid_color="FFEB84", end_type="max", end_color="63BE7B"))
    ws.conditional_formatting.add(f"D{first}:D{lr}", ColorScaleRule(start_type="min", start_color="FFFFFF",
                                  end_type="max", end_color="5B9BD5"))
    ws[f"A{total + 2}"] = ("Revenue per MQL = Conversion × 90d GMV per won seller. Total row uses an MQL-weighted "
                           "average (SUMPRODUCT) so it matches the SQL. Channels with <10 full-window sellers "
                           "(display, other, other_publicities) are too small to trust.")
    ws.freeze_panes = "B6"
    ws.row_dimensions[5].height = 45
    widths(ws, [20, 9, 9, 11, 13, 11, 12, 13, 13, 13, 10, 11, 8, 14])
    return first, total


def build_scenario(wb, assumptions, channels, first_cs):
    ws = wb.create_sheet("Scenario_Model", 2)
    ws["A1"] = "Budget scenario model — ASSUMED, ILLUSTRATIVE COSTS (the dataset has no ad spend)"
    ws["A1"].font = Font(bold=True, size=14, color="C00000")
    ws["A2"] = "Yellow cells are inputs. Replace the CPLs with real spend ÷ MQLs from the ad platforms to make this real."
    ws["A3"], ws["B3"] = "Take rate (marketplace commission)", 0.10
    ws["A4"], ws["B4"] = "CPL multiplier (stress test, 0.5–1.5)", 1.0
    ws["C3"] = "Assumed range 10%–20%"
    ws["C4"] = "1.0 = base case; applies to every channel"
    for c in ("B3", "B4"):
        ws[c].fill = INPUT
        ws[c].font = BOLD
    ws["B3"].number_format = "0%"
    ws["B4"].number_format = "0.00\"×\""
    dv1 = DataValidation(type="decimal", operator="between", formula1="0", formula2="0.5",
                         showErrorMessage=True, errorTitle="Take rate", error="Enter a take rate between 0% and 50%.")
    dv2 = DataValidation(type="decimal", operator="between", formula1="0.5", formula2="1.5",
                         showErrorMessage=True, errorTitle="CPL multiplier", error="Enter a multiplier between 0.5 and 1.5.")
    dv3 = DataValidation(type="decimal", operator="greaterThan", formula1="0",
                         showErrorMessage=True, errorTitle="CPL", error="CPL must be a positive number of R$.")
    for dv in (dv1, dv2, dv3):
        ws.add_data_validation(dv)
    dv1.add("B3"); dv2.add("B4")
    heads = ["Channel", "Assumed CPL (R$)", "Buyable per lead?", "MQLs (Jan–May)", "Effective CPL (R$)",
             "Assumed spend (R$)", "CAC per won seller (R$)", "CAC per activated seller (R$)",
             "90d GMV per R$ spent", "Payback (months)", "90d commission ROI"]
    ws.append([]); ws.append([]); ws.append(heads)
    style_header(ws, 7, len(heads))
    a = assumptions.set_index("channel")
    cs = "Channel_Summary"
    for i, ch in enumerate(channels):
        r = 8 + i
        m = f"MATCH($A{r},{cs}!$A${first_cs}:$A${first_cs + len(channels) - 1},0)"
        col = lambda L: f"INDEX({cs}!${L}${first_cs}:${L}${first_cs + len(channels) - 1},{m})"
        ws.append([
            ch, float(a.loc[ch, "assumed_cpl_brl"]), "yes" if a.loc[ch, "scalable_with_budget"] else "no",
            f"={col('B')}",
            f"=B{r}*$B$4",
            f"=D{r}*E{r}",
            f'=IFERROR(E{r}/{col("D")},"")',
            f'=IFERROR(G{r}/{col("G")},"")',
            f'=IFERROR({col("J")}/E{r},"")',
            f'=IFERROR(G{r}/(({col("I")}/3)*$B$3),"")',
            f'=IFERROR(I{r}*$B$3-1,"")',
        ])
        ws[f"B{r}"].fill = INPUT
        dv3.add(f"B{r}")
    last = 8 + len(channels) - 1
    fmt = {2: BRL, 4: NUM, 5: BRL2, 6: BRL, 7: BRL, 8: BRL, 9: DEC, 10: "0.0", 11: "0%"}
    for r in range(8, last + 1):
        for c, f in fmt.items():
            ws.cell(row=r, column=c).number_format = f
    ws.conditional_formatting.add(f"I8:I{last}", ColorScaleRule(start_type="min", start_color="F8696B",
                                  mid_type="percentile", mid_value=50, mid_color="FFEB84", end_type="max", end_color="63BE7B"))
    notes = [
        "How to read: CAC per activated seller = what it costs (assumed) to get one seller who actually sells.",
        "90d GMV per R$ = expected seller GMV in the first 90 days for every R$1 of assumed spend.",
        "Payback = months of commission (take rate × monthly GMV pace) to recover CAC per won seller.",
        "90d commission ROI = (90d GMV per R$ × take rate) − 1. Negative within 90 days is normal for seller acquisition.",
        "Display, other and other_publicities have fewer than 10 full-window sellers — do not act on them.",
        "Only 'buyable per lead' channels can absorb more budget linearly; test before shifting (see EXECUTIVE_SUMMARY.md).",
    ]
    for j, t in enumerate(notes):
        ws.cell(row=last + 2 + j, column=1, value=t)
    for j in range(len(notes)):
        ws.cell(row=last + 2 + j, column=1).fill = WARN if j == 0 else PatternFill()
    ws.row_dimensions[7].height = 45
    widths(ws, [36, 12, 10, 11, 11, 12, 13, 14, 11, 10, 11])


def build_cohort(wb):
    ws = wb.create_sheet("Cohort", 3)
    ws["A1"] = "Monthly cohorts — cumulative conversion by days since first contact (formulas over Leads_Data)"
    ws["A1"].font = TITLE
    ws["A2"] = "2017 cohorts look weak because closed-deal tracking starts Dec 2017 — the analysis uses Jan–May 2018."
    heads = ["Cohort (first contact)", "MQLs", "Won", "Conversion", "≤30 days", "≤60 days", "≤90 days", "≤180 days"]
    ws.append([]); ws.append(heads)
    style_header(ws, 4, len(heads))
    ws.append(["days →", None, None, None, 30, 60, 90, 180])
    months = [f"{y}-{m:02d}" for y, m in [(2017, i) for i in range(6, 13)] + [(2018, i) for i in range(1, 6)]]
    for i, mth in enumerate(months):
        r = 6 + i
        row = [mth, f"=COUNTIFS(LD_month,$A{r})", f"=COUNTIFS(LD_month,$A{r},LD_is_won,1)", f"=IFERROR(C{r}/B{r},0)"]
        for L in "EFGH":
            row.append(f'=IFERROR(COUNTIFS(LD_month,$A{r},LD_is_won,1,LD_days,">=0",LD_days,"<="&{L}$5)/$B{r},0)')
        ws.append(row)
    last = 6 + len(months) - 1
    for r in range(6, last + 1):
        for c in (4, 5, 6, 7, 8):
            ws.cell(row=r, column=c).number_format = PCT
        ws.cell(row=r, column=2).number_format = NUM
    ws.conditional_formatting.add(f"E6:H{last}", ColorScaleRule(start_type="num", start_value=0, start_color="FFFFFF",
                                  end_type="max", end_color="2370CD"))
    widths(ws, [20, 9, 8, 11, 10, 10, 10, 10])


def main():
    EXCEL.mkdir(exist_ok=True)
    con = duckdb.connect(str(WAREHOUSE), read_only=True)
    leads = con.sql(LEADS_SQL).df()
    con.close()
    q4 = pd.read_csv(RESULTS / "04_revenue_per_lead.csv")
    cap = float(q4["gmv_90d_cap_p99"].iloc[0])
    channels = list(pd.read_csv(RESULTS / "05_volume_vs_value.csv")["channel"])   # sorted by volume
    assumptions = pd.read_csv(RESULTS / "assumptions.csv")
    wb = Workbook()
    build_readme(wb)
    build_leads(wb, leads, cap)
    first_cs, _ = build_channel_summary(wb, channels, cap)
    build_scenario(wb, assumptions, channels, first_cs)
    build_cohort(wb)
    wb.calculation.fullCalcOnLoad = True     # Excel recalculates every formula when opened
    wb.save(OUT)
    print(f"saved {OUT.name}")


if __name__ == "__main__":
    main()
