"""Build the DuckDB warehouse: raw -> staging -> marts.

1. Load each raw CSV as an all-text table in schema `raw` (no type guessing,
   so every cast is explicit and visible in the staging SQL).
2. Run every .sql file in sql/01_staging then sql/02_marts, in file-name order.
"""
import duckdb

from config import RAW, RAW_FILES, SQL, WAREHOUSE


def run_sql_folder(con: duckdb.DuckDBPyConnection, folder: str) -> None:
    for path in sorted((SQL / folder).glob("*.sql")):
        con.execute(path.read_text(encoding="utf-8"))
        print(f"  ran {folder}/{path.name}")


def main() -> None:
    WAREHOUSE.parent.mkdir(parents=True, exist_ok=True)
    if WAREHOUSE.exists():
        WAREHOUSE.unlink()
    con = duckdb.connect(str(WAREHOUSE))
    con.execute("create schema raw")
    for table, file in RAW_FILES.items():
        csv = (RAW / file).as_posix()
        con.execute(
            f"create table raw.{table} as select * from read_csv('{csv}', header=true, all_varchar=true)"
        )
        n = con.execute(f"select count(*) from raw.{table}").fetchone()[0]
        print(f"  loaded raw.{table}: {n:,} rows")
    run_sql_folder(con, "01_staging")
    run_sql_folder(con, "02_marts")
    con.close()
    print(f"warehouse built: {WAREHOUSE.name}")


if __name__ == "__main__":
    main()
