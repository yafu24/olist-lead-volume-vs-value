"""Export the star schema as clean CSVs for Power BI (powerbi/model/) and data/processed/.

Booleans are exported as 1/0 integers (simpler to SUM in DAX), dates as ISO
yyyy-mm-dd, and long hash ids are kept as keys while readable labels are added.
"""
import shutil

import duckdb

from config import POWERBI, PROCESSED, RESULTS, WAREHOUSE

TABLES = {
    "fct_leads": """
        select mql_id, first_contact_date, contact_month, channel, landing_page_id,
               cast(in_analysis_cohort as int) as in_analysis_cohort,
               cast(is_won as int) as is_won, won_date, days_to_close,
               seller_id, sdr_id, sr_id, business_segment, lead_type, lead_behaviour_primary, business_type,
               cast(flag_won_before_contact as int) as flag_won_before_contact,
               cast(has_full_90d_window as int) as has_full_90d_window,
               cast(has_full_180d_window as int) as has_full_180d_window,
               first_sale_date, days_to_first_sale,
               cast(is_activated as int) as is_activated,
               cast(is_activated_90d as int) as is_activated_90d,
               orders_total, gmv_total, gmv_90d, gmv_180d
        from fct_leads order by first_contact_date, mql_id""",
    "fct_seller_sales": """
        select sale_key, order_id, order_item_id, seller_id, mql_id, channel, won_date,
               order_purchase_date, order_status, cast(is_gmv_eligible as int) as is_gmv_eligible,
               price, freight_value, days_since_won,
               cast(is_within_90d as int) as is_within_90d, cast(is_within_180d as int) as is_within_180d
        from fct_seller_sales order by order_purchase_date, sale_key""",
    "dim_channel": "select * from dim_channel order by sort_order",
    "dim_date": "select * from dim_date order by date_day",
    "dim_landing_page": "select * exclude (is_high_volume), cast(is_high_volume as int) as is_high_volume from dim_landing_page order by landing_page_label",
    "dim_seller": """select * exclude (has_company, has_gtin, flag_revenue_not_declared, flag_revenue_outlier),
                            cast(flag_revenue_not_declared as int) as flag_revenue_not_declared,
                            cast(flag_revenue_outlier as int) as flag_revenue_outlier
                     from dim_seller order by won_date, seller_id""",
    "dim_sales_rep": "select rep_id, rep_label, deals_as_sdr, deals_as_sr, cast(is_sdr as int) as is_sdr, cast(is_sr as int) as is_sr from dim_sales_rep order by rep_label",
}


def main() -> None:
    model = POWERBI / "model"
    model.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(WAREHOUSE), read_only=True)
    for name, sql in TABLES.items():
        df = con.sql(sql).df()
        df.to_csv(PROCESSED / f"{name}.csv", index=False, date_format="%Y-%m-%d")
        shutil.copy(PROCESSED / f"{name}.csv", model / f"{name}.csv")
        print(f"  {name}: {len(df):,} rows")
    con.close()
    shutil.copy(RESULTS / "assumptions.csv", model / "assumptions.csv")


if __name__ == "__main__":
    main()
