"""Shared paths for every script in the project (no absolute paths)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
WAREHOUSE = ROOT / "warehouse" / "olist.duckdb"
SQL = ROOT / "sql"
RESULTS = ROOT / "results"
IMAGES = ROOT / "images"
POWERBI = ROOT / "powerbi"
EXCEL = ROOT / "excel"
DOCS = ROOT / "docs"

# raw table name -> csv file
RAW_FILES = {
    "marketing_qualified_leads": "olist_marketing_qualified_leads_dataset.csv",
    "closed_deals": "olist_closed_deals_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
}
