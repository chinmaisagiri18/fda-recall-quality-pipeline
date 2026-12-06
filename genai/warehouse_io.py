"""Read distinct recall reasons and write classifications to DuckDB or Snowflake."""
from __future__ import annotations

import os
from dataclasses import dataclass

import pandas as pd

CLASS_COLS = ["reason_hash", "root_cause_code", "confidence", "method", "model", "classified_at"]


@dataclass
class Warehouse:
    duckdb_path: str | None = None  # None -> Snowflake from SNOWFLAKE_* env vars

    def _sf(self):
        import snowflake.connector  # installed with dbt-snowflake
        return snowflake.connector.connect(
            account=os.environ["SNOWFLAKE_ACCOUNT"], user=os.environ["SNOWFLAKE_USER"],
            password=os.environ["SNOWFLAKE_PASSWORD"], role=os.getenv("SNOWFLAKE_ROLE", "TRANSFORMER"),
            warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", "RECALLS_WH"), database="RECALLS", schema="RAW")

    def distinct_reasons(self) -> pd.DataFrame:
        sql = """select reason_hash, min(reason_for_recall) as reason_for_recall, count(*) as n_recalls
                 from raw.drug_enforcement where reason_for_recall is not null group by 1"""
        if self.duckdb_path:
            import duckdb
            with duckdb.connect(self.duckdb_path) as con:
                return con.execute(sql).df()
        with self._sf() as con:
            df = pd.read_sql(sql, con)
        df.columns = [c.lower() for c in df.columns]
        return df

    def already_classified(self, method: str) -> set[str]:
        sql = f"select distinct reason_hash from raw.recall_reason_classifications where method = '{method}'"
        try:
            if self.duckdb_path:
                import duckdb
                with duckdb.connect(self.duckdb_path) as con:
                    return {r[0] for r in con.execute(sql).fetchall()}
            with self._sf() as con:
                return {r[0] for r in con.cursor().execute(sql).fetchall()}
        except Exception:
            return set()

    def write_classifications(self, df: pd.DataFrame) -> None:
        df = df[CLASS_COLS]
        if self.duckdb_path:
            import duckdb
            with duckdb.connect(self.duckdb_path) as con:
                con.execute("create schema if not exists raw")
                con.execute("""create table if not exists raw.recall_reason_classifications (
                    reason_hash varchar, root_cause_code varchar, confidence double,
                    method varchar, model varchar, classified_at varchar)""")
                con.register("new_rows", df)
                con.execute("insert into raw.recall_reason_classifications select * from new_rows")
            return
        from snowflake.connector.pandas_tools import write_pandas
        with self._sf() as con:
            write_pandas(con, df.rename(columns=str.upper), "RECALL_REASON_CLASSIFICATIONS")
