# Power BI build guide (≈ 2–3 hours)

How to build the 5-page report (plus a drill-through and a tooltip page) from the CSVs in `powerbi/model/`.
Layout mock-ups of each page are in `images/pbi_page*.png`. Use them as the target.
Everything here works in the free **Power BI Desktop** (Windows).

---

## 0. Setup (20 min)

1. **Get Data → Text/CSV** → load all 8 files in `powerbi/model/`. Click **Transform Data** (not Load).
2. In Power Query set data types exactly as listed in `relationships.md` → "Data types". Close & Apply.
3. **Model view** → create the 10 relationships in `relationships.md` (drag column onto column; double-click a line to edit;
   untick *Make this relationship active* for #3 and #7).
4. Select `dim_date` → Table tools → **Mark as date table** (`date_day`).
5. Sort columns: `month_name` by `month_number`, `month_label` by `year_month_sort`, `channel_label` by `sort_order`.
6. **View → Themes → Browse for themes** → `powerbi/theme.json`.
7. Create the `_Measures` table and the 30 measures from `DAX_measures.md` (start with 1–3 and 6–16; add the rest as you build).
8. Create the two what-if parameters (`CPL Multiplier`, `Take Rate`) — Modeling → New parameter → Numeric range.
9. Hide technical columns from report view (right-click → Hide): all `*_id` hash columns except on `dim_*` keys, and `sale_key`.

### Check your numbers
With a page filter `fct_leads[in_analysis_cohort] = 1` and no other filters, a card should show:

| Measure | Expected |
|---|---|
| Total MQLs | {{cohort_mqls}} |
| Won Deals | {{cohort_won}} |
| Conversion Rate | {{cohort_conversion}} |
| Activation Rate (90d) | {{activation_90d}} |
| Never-Sold Sellers | {{never_sold}} |
| Avg Revenue per MQL (weighted) | {{avg_rpm}} |
| Revenue per MQL (90d) for Paid search | {{rpm_paid_search}} |
| Revenue per MQL (90d) for Social | {{rpm_social}} |
| CAC per Won Seller for Paid search (assumed CPL, multiplier 1.0) | {{cac_won_paid_search}} |

If a number is off, the usual causes are: a missing page filter, a relationship pointing the wrong way, or a 0/1 column still typed as text.

---

## Page 1 — Executive overview (30 min)
Page filter: `in_analysis_cohort = 1`.

1. **4 KPI cards** across the top (Card visual): Total MQLs · Conversion Rate · Activation Rate (90d) · Avg Revenue per MQL (weighted).
   Format → Callout value font 28; Category label on.
2. **Lead volume vs lead value** (Clustered bar chart): Y-axis `dim_channel[channel_label]`; X-axis `Share of MQLs` and
   `Share of Expected GMV`. Sort by Share of MQLs. Data labels on. Colours: Share of MQLs light grey, Share of Expected GMV blue.
   Title: *"Social brings {{share_mqls_social}} of leads but {{share_gmv_social}} of the value"*.
3. **Revenue per MQL by channel** (Bar chart): Y `channel_label`, X `Revenue per MQL (90d)`, sort descending.
   Add an **Average line** (Analytics pane) or a constant line = Avg Revenue per MQL (weighted).
   Conditional formatting on bars: Colors → fx → Field value? Simpler: Rules on `Value Index` (< 0.5 orange, > 1.2 blue).
4. **Takeaway text box**: "A paid-search lead is worth {{rpm_ratio_paid_vs_social_x}} a social lead. Shift budget only after a test."
5. **Bookmarks "Volume view" / "Value view"**: duplicate chart 3 with X = Total MQLs. View → Bookmarks. Hide the value chart
   → Add bookmark "Volume view"; swap visibility → Add "Value view". Insert two buttons (Insert → Buttons → Blank),
   Action → Bookmark. Now one click flips the story from "who brings leads" to "who brings value".

## Page 2 — Funnel (25 min)
Page filter: `in_analysis_cohort = 1`.

1. **Funnel visual**: there is no built-in "multi-measure" funnel, so build a small table: Home → Enter data, table
   `FunnelStage` with columns `Stage` (MQL, Won, Activated 90d) and `Order` (1,2,3). Sort Stage by Order. Measure:
   ```DAX
   Funnel Value =
   SWITCH ( SELECTEDVALUE ( FunnelStage[Stage] ),
       "MQL", [Total MQLs],
       "Won", [Won Deals],
       "Activated 90d", [Activated Sellers (90d)] )
   ```
   Funnel visual: Category = `FunnelStage[Stage]`, Values = `Funnel Value`.
   *(Activated counts only sellers with a full 90-day window, so the last step is slightly conservative — say so in the tooltip.)*
2. **Matrix**: rows `channel_label`; values Total MQLs, Won Deals, Conversion Rate, Activation Rate (90d), Never-Sold Sellers.
   Conditional formatting → Background color on Conversion Rate and Activation Rate (gradient).
3. **Slicers** (one row at the top): `channel_label` (dropdown), `dim_seller[business_segment]` (dropdown),
   `dim_date[month_label]` (list). Tip: Format → Slicer settings → Single select off.

## Page 3 — Cohorts & speed (25 min)
**No** cohort page filter (shows Jun 2017 – May 2018 on purpose).

1. **Cohort matrix**: rows `dim_date[month_label]` (first-contact month), values Total MQLs, Conversion Rate, plus:
   ```DAX
   Won within 30d % =
   DIVIDE ( CALCULATE ( [Won Deals], fct_leads[days_to_close] >= 0, fct_leads[days_to_close] <= 30 ), [Total MQLs] )
   ```
   and the same for 90 days. Conditional formatting → background color scale (white → blue).
2. Text box: "2017 cohorts look weak because closed-deal tracking only starts in Dec 2017 — headline metrics use Jan–May 2018."
3. **Days-to-close distribution**: Column chart, X = `fct_leads[days_to_close]` with **New group** → Bin size 15 days,
   Y = Won Deals. Add a small multiples by `channel_group`, or a table with Median Days to Close by channel.
4. Line chart: X `month_label`, Y `Running Total MQLs`, secondary visual (not secondary axis!) `MQLs MoM %` as a separate column chart.

## Page 4 — Budget scenario, ASSUMED costs (25 min)
Page filter: `in_analysis_cohort = 1`. Put a red text box at the top: **"Costs are ASSUMED and ILLUSTRATIVE — replace assumptions.csv with real spend."**

1. Add the two parameter **slicers** (`CPL Multiplier`, `Take Rate`) — they were created with the parameters.
2. **Table**: channel_label, Assumed Spend, CAC per Won Seller, CAC per Activated Seller, GMV per R$ Spent (90d), Payback Months.
   Conditional formatting → Data bars on CAC per Activated Seller; color scale on GMV per R$.
3. **Bar chart**: CAC per Activated Seller by channel (ascending).
4. Move the CPL Multiplier slider: CAC and GMV per R$ should move; the *ranking* of paid search vs social should not
   (paid search beats social unless its CPL is more than {{breakeven_cpl_ratio_x}} social's).

## Page 5 — Seller quality (25 min)
Page filter: `in_analysis_cohort = 1`.

1. **Bar chart**: `dim_seller[lead_type]` × GMV 90d per Won Seller; tooltip Activation Rate (90d).
2. **Matrix**: rows `business_segment`, values Won Sellers (full 90d), Activation Rate (90d), GMV 90d per Won Seller;
   add a visual-level filter `Won Sellers (full 90d) ≥ 10`.
3. **Pareto chart**: Line and clustered column chart. X = `dim_seller[seller_id]` sorted by Seller GMV descending,
   columns = Seller GMV, line = Cumulative GMV %. (X labels off — there are hundreds of sellers.)
   Expected: the curve passes about {{top10_gmv_share_round}} at the first 10% of sellers.
4. **Drill-through page "Seller detail"**: new page; drag `dim_seller[seller_id]` into *Drill through* well.
   Add cards (channel, lead_type, business_segment, won_date) from `dim_seller`, a card with Seller GMV, and a
   line chart of GMV by `dim_date[month_label]`. Now right-click any seller on page 5 → Drill through → Seller detail.

## Tooltip page (10 min)
New page → Format → Page information → **Allow use as tooltip** on; Canvas settings → Type: Tooltip.
Add cards: Total MQLs, Conversion Rate, Activation Rate (90d), Revenue per MQL (90d), Channel Rank by Revenue per MQL.
On page 1's bar chart → Format → Tooltips → Type: Report page → pick this page. Hovering a channel now shows its mini-scorecard.

## Publish / export (10 min)
- **Screenshot for the README**: View each page at 100%, Windows `Win+Shift+S`, save to `images/powerbi_page1.png` etc.,
  and add them to the README under "Power BI report".
- **PDF**: File → Export → Export to PDF.
- **Publish to web** (optional, public!): needs a free Power BI service account: File → Publish → choose My workspace →
  in the service: File → Embed report → Publish to web. Only do this with public data like this dataset.
- Save the `.pbix` in `powerbi/` and commit it (it is small) so reviewers can open it.
