"""Export the gold (marts) tables to CSV for Tableau.

The free Tableau edition (Tableau Public / Desktop Free Edition) cannot connect
to Snowflake, so this writes one CSV per star-schema table. In Tableau, add
fct_recall_event first and relate each dimension on its key (see tableau/README.md).

    python -m reports.export_for_tableau                       # from local DuckDB
    python -m reports.export_for_tableau --snowflake           # from Snowflake (SNOWFLAKE_* env vars)
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

TABLES = ["fct_recall_event", "dim_firm", "dim_product", "dim_root_cause",
          "dim_classification", "dim_date", "mart_root_cause_monthly"]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--db", default="data/recalls.duckdb")
    p.add_argument("--snowflake", action="store_true")
    p.add_argument("--out", default="tableau/data")
    args = p.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    if args.snowflake:
        import pandas as pd
        import snowflake.connector
        con = snowflake.connector.connect(
            account=os.environ["SNOWFLAKE_ACCOUNT"], user=os.environ["SNOWFLAKE_USER"],
            password=os.environ["SNOWFLAKE_PASSWORD"], role="TRANSFORMER", warehouse="RECALLS_WH",
            database="RECALLS", schema="MARTS")
        for t in TABLES:
            df = pd.read_sql(f"select * from {t}", con)
            df.columns = [c.lower() for c in df.columns]
            df.to_csv(out / f"{t}.csv", index=False)
    else:
        import duckdb
        con = duckdb.connect(args.db, read_only=True)
        for t in TABLES:
            con.execute(f"copy (select * from marts.{t}) to '{(out / f'{t}.csv').as_posix()}' (header, delimiter ',')")
    print(f"Wrote {len(TABLES)} CSVs to {out}/")


if __name__ == "__main__":
    main()
