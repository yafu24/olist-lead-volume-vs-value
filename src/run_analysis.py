"""Run every query in sql/03_analysis and save each result to results/<name>.csv."""
import duckdb
import pandas as pd

from config import RESULTS, SQL, WAREHOUSE


def run_query_file(con: duckdb.DuckDBPyConnection, path) -> pd.DataFrame:
    return con.sql(path.read_text(encoding="utf-8")).df()


def main() -> dict:
    RESULTS.mkdir(exist_ok=True)
    con = duckdb.connect(str(WAREHOUSE), read_only=True)
    out = {}
    for path in sorted((SQL / "03_analysis").glob("*.sql")):
        df = run_query_file(con, path)
        df.to_csv(RESULTS / f"{path.stem}.csv", index=False)
        out[path.stem] = df
        print(f"  {path.stem}: {len(df)} rows")
    con.close()
    return out


if __name__ == "__main__":
    main()
