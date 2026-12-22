# Power BI relationships (star schema)

Load every CSV in `powerbi/model/` (Get Data → Text/CSV). Then open **Model view** and create the relationships below.
Power BI may auto-detect some; delete any it guesses that are not in this list.

| # | From (many side) | To (one side) | Cardinality | Cross-filter | Active | Why |
|---|---|---|---|---|---|---|
| 1 | `fct_leads[channel]` | `dim_channel[channel]` | Many-to-one | Single | ✅ | Slice every lead metric by channel / channel group. |
| 2 | `fct_leads[first_contact_date]` | `dim_date[date_day]` | Many-to-one | Single | ✅ | Leads "belong" to the day they first contacted us (cohort date). |
| 3 | `fct_leads[won_date]` | `dim_date[date_day]` | Many-to-one | Single | ❌ inactive | Second date role. Use with `USERELATIONSHIP` when you want deals by the day they closed. Only one path between two tables can be active. |
| 4 | `fct_leads[landing_page_id]` | `dim_landing_page[landing_page_id]` | Many-to-one | Single | ✅ | Landing-page analysis. |
| 5 | `fct_leads[seller_id]` | `dim_seller[seller_id]` | Many-to-one | Single | ✅ | Seller profile for won leads (blank for leads that never closed — that's fine). |
| 6 | `fct_leads[sr_id]` | `dim_sales_rep[rep_id]` | Many-to-one | Single | ✅ | Sales rep who closed the deal. |
| 7 | `fct_leads[sdr_id]` | `dim_sales_rep[rep_id]` | Many-to-one | Single | ❌ inactive | Second role (the SDR who qualified the lead); use `USERELATIONSHIP`. |
| 8 | `fct_seller_sales[seller_id]` | `dim_seller[seller_id]` | Many-to-one | Single | ✅ | Order lines of each funnel seller. |
| 9 | `fct_seller_sales[order_purchase_date]` | `dim_date[date_day]` | Many-to-one | Single | ✅ | Sales by order date. |
| 10 | `fct_seller_sales[channel]` | `dim_channel[channel]` | Many-to-one | Single | ✅ | GMV by the channel that brought the seller. |

`assumptions` stays **disconnected** (no relationship). Measures read it with `LOOKUPVALUE`, which keeps the assumed costs visibly separate from real data.
The two what-if parameters (`CPL Multiplier`, `Take Rate`) are also disconnected tables created by Power BI.

## Why single-direction filters?
Filters flow from dimensions (the "lookup" tables) down to facts. Bi-directional filters can create ambiguous paths
(e.g. `dim_channel → fct_seller_sales → dim_seller → fct_leads` *and* `dim_channel → fct_leads`) and slow the model.
A beginner-safe rule: **every relationship one-to-many, single direction, dimension → fact.**

## Data types to set in Power Query (Transform Data)
- All `*_date` and `date_day` / `month_start` / `week_start` columns → **Date**.
- `gmv_*`, `price`, `freight_value`, `assumed_cpl_brl`, `declared_*` → **Decimal number** (Fixed decimal for money is fine).
- All 0/1 flag columns (`is_*`, `has_*`, `in_analysis_cohort`, `flag_*`) → **Whole number**.
- `dim_date[month_name]` → Column tools → **Sort by column** `month_number`; `dim_date[month_label]` → sort by `year_month_sort`.
- `dim_channel[channel_label]` → sort by `sort_order`.
- Mark `dim_date` as the date table: select it → Table tools → **Mark as date table** → `date_day`.
