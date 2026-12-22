"""Data-quality tests for the warehouse. Run: pytest -q"""
import pandas as pd
import pytest
from conftest import scalar

from config import RAW, RAW_FILES

# ---------- primary keys are unique ----------
PRIMARY_KEYS = {
    "stg_mql": "mql_id",
    "stg_closed_deals": "mql_id",
    "stg_orders": "order_id",
    "fct_leads": "mql_id",
    "fct_seller_sales": "sale_key",
    "dim_channel": "channel",
    "dim_date": "date_day",
    "dim_landing_page": "landing_page_id",
    "dim_seller": "seller_id",
    "dim_sales_rep": "rep_id",
}


@pytest.mark.parametrize("table,key", PRIMARY_KEYS.items())
def test_primary_key_unique_and_not_null(con, table, key):
    total = scalar(con, f"select count(*) from {table}")
    distinct = scalar(con, f"select count(distinct {key}) from {table}")
    nulls = scalar(con, f"select count(*) from {table} where {key} is null")
    assert total == distinct, f"{table}.{key} has duplicates"
    assert nulls == 0, f"{table}.{key} has nulls"


# ---------- foreign keys: no orphans ----------
FOREIGN_KEYS = [
    ("fct_leads", "channel", "dim_channel", "channel"),
    ("fct_leads", "landing_page_id", "dim_landing_page", "landing_page_id"),
    ("fct_leads", "first_contact_date", "dim_date", "date_day"),
    ("fct_leads", "seller_id", "dim_seller", "seller_id"),
    ("fct_leads", "sr_id", "dim_sales_rep", "rep_id"),
    ("fct_leads", "sdr_id", "dim_sales_rep", "rep_id"),
    ("fct_seller_sales", "seller_id", "dim_seller", "seller_id"),
    ("fct_seller_sales", "order_purchase_date", "dim_date", "date_day"),
    ("fct_seller_sales", "mql_id", "fct_leads", "mql_id"),
    ("stg_closed_deals", "mql_id", "stg_mql", "mql_id"),
]


@pytest.mark.parametrize("child,ckey,parent,pkey", FOREIGN_KEYS)
def test_no_orphan_foreign_keys(con, child, ckey, parent, pkey):
    orphans = scalar(con, f"""
        select count(*) from {child} c
        where c.{ckey} is not null
          and not exists (select 1 from {parent} p where p.{pkey} = c.{ckey})""")
    assert orphans == 0, f"{orphans} orphan {child}.{ckey} values"


# ---------- business rules ----------
def test_won_date_not_before_first_contact_except_flagged(con):
    """Won leads should close on/after first contact. Violations must be flagged, not hidden."""
    unflagged = scalar(con, """select count(*) from fct_leads
                               where is_won and won_date < first_contact_date and not flag_won_before_contact""")
    flagged = scalar(con, "select count(*) from fct_leads where flag_won_before_contact")
    assert unflagged == 0
    assert flagged <= 5, "more date violations than expected - investigate"


def test_every_won_lead_has_seller_and_won_date(con):
    assert scalar(con, "select count(*) from fct_leads where is_won and (seller_id is null or won_date is null)") == 0


def test_no_sales_before_won_date(con):
    assert scalar(con, "select count(*) from fct_seller_sales where days_since_won < 0") == 0


def test_gmv_windows_are_nested(con):
    assert scalar(con, "select count(*) from fct_leads where gmv_90d > gmv_180d or gmv_180d > gmv_total") == 0


def test_activation_implies_won(con):
    assert scalar(con, "select count(*) from fct_leads where is_activated and not is_won") == 0


def test_channel_never_null(con):
    assert scalar(con, "select count(*) from fct_leads where channel is null or channel = ''") == 0


# ---------- reconciliation with raw files ----------
def _raw_rows(table):
    return len(pd.read_csv(RAW / RAW_FILES[table], dtype=str))


def test_mql_rows_reconcile(con):
    assert scalar(con, "select count(*) from fct_leads") == _raw_rows("marketing_qualified_leads")


def test_closed_deal_rows_reconcile(con):
    assert scalar(con, "select count(*) from fct_leads where is_won") == _raw_rows("closed_deals")


def test_seller_sales_reconcile_with_raw_items(con):
    """Every raw order item of a funnel seller (up to data_end_date) must be in fct_seller_sales."""
    items = pd.read_csv(RAW / RAW_FILES["order_items"], dtype={"price": float})
    orders = pd.read_csv(RAW / RAW_FILES["orders"], parse_dates=["order_purchase_timestamp"])
    deals = pd.read_csv(RAW / RAW_FILES["closed_deals"])
    m = items.merge(orders, on="order_id").query("seller_id in @deals.seller_id")
    m = m[m["order_purchase_timestamp"] < "2018-09-01"]
    assert scalar(con, "select count(*) from fct_seller_sales") == len(m)
    gmv_raw = m.loc[~m["order_status"].isin(["canceled", "unavailable"]), "price"].sum()
    gmv_wh = float(scalar(con, "select sum(gmv_total) from fct_leads"))
    assert abs(gmv_raw - gmv_wh) < 0.01


def test_date_dimension_is_continuous(con):
    days = scalar(con, "select count(*) from dim_date")
    span = scalar(con, "select date_diff('day', min(date_day), max(date_day)) + 1 from dim_date")
    assert days == span
