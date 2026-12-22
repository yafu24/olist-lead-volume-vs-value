# Data dictionary & cleaning rules

Pipeline: `data/raw/*.csv` → `raw.*` (all-text copies) → `stg_*` (cleaned, typed) → marts (`dim_*`, `fct_*`).
All tables live in `warehouse/olist.duckdb`, rebuilt by `python run_all.py`. Raw-file profile: [data_profile.md](data_profile.md).

## Cleaning rules (and why)

| # | Rule | Where | Why |
|---|------|-------|-----|
| C1 | Raw CSVs loaded as all-text; every type cast is written explicitly in staging SQL | `src/build_warehouse.py` | No silent type guessing; a reviewer sees every conversion. |
| C2 | IDs and categorical text are `lower(trim())` | all staging | Prevents "Paid_Search " and "paid_search" being two channels. |
| C3 | NULL/blank `origin` → `'unknown'` (60 rows), merged with the 1,099 rows already labelled `unknown`; `flag_origin_missing` keeps the distinction | `stg_mql` | Every lead must belong to a channel, but we never pretend to know the source. |
| C4 | NULL `business_segment`, `lead_type`, `lead_behaviour_profile`, `business_type` → `'unknown'` | `stg_closed_deals` | Keeps these deals visible in group-bys instead of silently dropped. |
| C5 | `lead_behaviour_profile` with two values ("cat, wolf") kept as-is; first value stored as `lead_behaviour_primary` | `stg_closed_deals` | 16 deals have mixed profiles; the primary profile keeps groups readable. |
| C6 | `has_company` / `has_gtin` text → boolean (NULL stays NULL = not asked) | `stg_closed_deals` | ~92% blank: these fields were only collected for a minority of deals, so they are not used in the analysis. |
| C7 | `declared_monthly_revenue = 0` → `flag_revenue_not_declared`; ≥ 1,000,000 → `flag_revenue_outlier` | `stg_closed_deals` | 0 means "not declared", not zero revenue; a few self-declared values (up to 50M) are implausible. Flagged, not deleted. |
| C8 | Deals with `won_date < first_contact_date` → `flag_won_before_contact` (1 deal) | `stg_closed_deals`, `fct_leads` | Impossible ordering = data-entry issue. Flagged, kept (excluded from days-to-close stats by the analysis queries). |
| C9 | Orders with status `canceled` or `unavailable` → `is_gmv_eligible = FALSE` | `stg_orders` | They never became revenue. Rows kept for transparency; excluded from GMV, activation and order counts. |
| C10 | Orders after `data_end_date` (2018-08-31) excluded from `fct_seller_sales` | `fct_seller_sales` | Order data effectively stops in Aug-2018 (20 orders after it, none from funnel sellers). |
| C11 | GMV = item `price` (BRL), freight excluded | `fct_seller_sales` | Freight is passed through to logistics; price is what the seller sold. |
| C12 | Defensive `ROW_NUMBER()` de-duplication on primary keys | `stg_mql`, `stg_closed_deals` | Raw files currently have 0 duplicate keys; the rule protects future refreshes. |
| C13 | All parameters/thresholds in one table, `params` | `sql/01_staging/00_params.sql` | One place to read and change every rule. |

## Tables

### `params` (1 row)
`data_end_date` 2018-08-31 · `cohort_start` 2018-01-01 · `cohort_end` 2018-05-31 · `gmv_window_short` 90 · `gmv_window_long` 180 · `min_mqls_channel` 100 · `min_mqls_landing_page` 30 · `declared_revenue_outlier` 1,000,000.

### `fct_leads` — one row per MQL (8,000 rows)
| column | meaning |
|---|---|
| mql_id | Lead id (PK) |
| first_contact_date / contact_month | Date the lead filled the form / its month (cohort key) |
| channel | Acquisition channel (cleaned `origin`) → `dim_channel` |
| landing_page_id | → `dim_landing_page` |
| flag_origin_missing | Origin was blank in the raw file |
| in_analysis_cohort | First contact between 2018-01-01 and 2018-05-31 (see methodology) |
| is_won, won_date, days_to_close | Closed-deal outcome; days from first contact to won |
| seller_id, sdr_id, sr_id | New seller id; sales development rep; sales rep → `dim_seller`, `dim_sales_rep` |
| business_segment, lead_type, lead_behaviour_primary, business_type | Deal profile captured by sales |
| flag_won_before_contact | Rule C8 |
| is_won_before_data_end | Won on/before 2018-08-31 (could have sold in the data window) |
| has_full_90d_window / has_full_180d_window | Won early enough for a complete 90/180-day sales window before 2018-08-31 |
| first_sale_date, days_to_first_sale | First GMV-eligible order of the seller |
| is_activated | Seller made ≥1 GMV-eligible sale by 2018-08-31 |
| is_activated_90d | First sale within 90 days of won date |
| orders_total, gmv_total, gmv_90d, gmv_180d | Orders and GMV (BRL); 0 for leads with no sales so that SUM ÷ COUNT = value per lead |

### `fct_seller_sales` — one row per order item of a funnel seller (5,044 rows)
`sale_key` (PK = order_id-order_item_id), `order_id`, `order_item_id`, `seller_id`, `mql_id`, `channel`, `won_date`, `order_purchase_date`, `order_status`, `is_gmv_eligible`, `price`, `freight_value`, `days_since_won`, `is_within_90d` (purchase < won_date + 90), `is_within_180d`.

### Dimensions
| table | grain | key columns |
|---|---|---|
| `dim_date` | 1 row/day, 2017-06-01 → 2018-12-31 | date_day, year, quarter, month_number, month_name, month_label, year_month, year_month_sort, month_start, week_start, day_of_week, is_weekend |
| `dim_channel` | 1 row/channel (10) | channel, channel_label, channel_group (Paid media / Owned & earned / Social / Unattributed), sort_order (by MQL volume) |
| `dim_landing_page` | 1 row/page (495) | landing_page_id, landing_page_label (LP-001 = most MQLs), mqls_all_time, first_seen, last_seen, is_high_volume (≥30 MQLs) |
| `dim_seller` | 1 row/won seller (842) | seller_id, mql_id, channel, won_date, segment, lead type, behaviour, business_type, declared fields + flags, seller_state/city (`not_in_orders` if the seller never appears in orders) |
| `dim_sales_rep` | 1 row/person id (41) | rep_id, rep_label (REP-01…), deals_as_sdr, deals_as_sr, is_sdr, is_sr |

### Staging tables
`stg_mql`, `stg_closed_deals`, `stg_orders`, `stg_order_items`, `stg_sellers` — typed, cleaned copies of the raw files following the rules above. Not used directly by analysis queries except through the marts.

### Not used
`customers`, `geolocation`, `payments`, `reviews`, `products`, `category translation` — downloaded but not needed for the channel-value question (GMV comes from order items; status from orders).
