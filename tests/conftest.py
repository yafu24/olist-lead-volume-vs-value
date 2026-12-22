import sys
from pathlib import Path

import duckdb
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from config import WAREHOUSE  # noqa: E402


@pytest.fixture(scope="session")
def con():
    if not WAREHOUSE.exists():
        pytest.skip("warehouse not built - run python run_all.py first")
    c = duckdb.connect(str(WAREHOUSE), read_only=True)
    yield c
    c.close()


def scalar(con, sql):
    """Run a query that returns a single value."""
    return con.sql(sql).fetchall()[0][0]
